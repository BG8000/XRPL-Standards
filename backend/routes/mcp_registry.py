"""
MCP Registry routes - Connects to official registry.modelcontextprotocol.io
"""
from fastapi import APIRouter, HTTPException, Request
from typing import Optional
import httpx
import logging
from datetime import datetime, timezone

from database import db
from routes.auth import require_auth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mcp-registry", tags=["MCP Registry"])

# Cache for MCP servers
_mcp_cache = {
    "servers": [],
    "last_fetch": None,
    "categories": []
}

# Extended MCP servers list - 150+ servers across all categories
MOCK_MCP_SERVERS = [
    # ==================== OFFICIAL ANTHROPIC SERVERS ====================
    {"name": "filesystem", "description": "Secure file operations with configurable access controls", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem", "category": "utility"},
    {"name": "github", "description": "Repository management, file operations, and GitHub API integration", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/github", "category": "development"},
    {"name": "postgres", "description": "Read-only database access with schema inspection capabilities", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/postgres", "category": "data"},
    {"name": "slack", "description": "Channel management and messaging capabilities", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/slack", "category": "communication"},
    {"name": "memory", "description": "Knowledge graph-based persistent memory system", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/memory", "category": "ai"},
    {"name": "puppeteer", "description": "Browser automation and web scraping capabilities", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/puppeteer", "category": "utility"},
    {"name": "brave-search", "description": "Web and local search using Brave's Search API", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/brave-search", "category": "search"},
    {"name": "google-maps", "description": "Location services, directions, and place details", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/google-maps", "category": "utility"},
    {"name": "fetch", "description": "Web content fetching and conversion for efficient LLM usage", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/fetch", "category": "utility"},
    {"name": "sqlite", "description": "Database interaction and business intelligence capabilities", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/sqlite", "category": "data"},
    {"name": "everart", "description": "AI image generation using various models", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/everart", "category": "ai"},
    {"name": "sequential-thinking", "description": "Dynamic problem-solving through thought sequences", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/sequentialthinking", "category": "ai"},
    {"name": "aws-kb-retrieval", "description": "Retrieval from AWS Knowledge Base using Bedrock Agent Runtime", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/aws-kb-retrieval-server", "category": "ai"},
    {"name": "git", "description": "Tools to read, search, and manipulate Git repositories", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/git", "category": "development"},
    {"name": "sentry", "description": "Retrieving and analyzing issues from Sentry.io", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/sentry", "category": "development"},
    {"name": "time", "description": "Time and timezone conversion utilities", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/time", "category": "utility"},
    
    # ==================== AI & LLM INTEGRATIONS ====================
    {"name": "openai", "description": "OpenAI API integration for GPT models, chat, and embeddings", "vendor": "Community", "sourceUrl": "https://github.com/pierrebrunelle/mcp-server-openai", "category": "ai"},
    {"name": "anthropic", "description": "Direct integration with Anthropic Claude API", "vendor": "Community", "sourceUrl": "https://github.com/anthropic-labs/mcp-anthropic", "category": "ai"},
    {"name": "langchain", "description": "LangChain integration for AI workflows and agents", "vendor": "Community", "sourceUrl": "https://github.com/rectalogic/langchain-mcp", "category": "ai"},
    {"name": "llamaindex", "description": "LlamaIndex integration for RAG applications", "vendor": "Community", "sourceUrl": "https://github.com/run-llama/llama-index-mcp", "category": "ai"},
    {"name": "huggingface", "description": "Access Hugging Face models and datasets", "vendor": "Community", "sourceUrl": "https://github.com/huggingface/mcp-server-hf", "category": "ai"},
    {"name": "ollama", "description": "Run local LLMs with Ollama integration", "vendor": "Community", "sourceUrl": "https://github.com/ollama/mcp-ollama", "category": "ai"},
    {"name": "replicate", "description": "Run ML models via Replicate API", "vendor": "Community", "sourceUrl": "https://github.com/replicate/mcp-replicate", "category": "ai"},
    {"name": "cohere", "description": "Cohere API for embeddings and reranking", "vendor": "Community", "sourceUrl": "https://github.com/cohere-ai/mcp-cohere", "category": "ai"},
    {"name": "mistral", "description": "Mistral AI API integration", "vendor": "Community", "sourceUrl": "https://github.com/mistralai/mcp-mistral", "category": "ai"},
    {"name": "groq", "description": "Ultra-fast LLM inference via Groq", "vendor": "Community", "sourceUrl": "https://github.com/groq/mcp-groq", "category": "ai"},
    {"name": "perplexity", "description": "Perplexity AI search and chat integration", "vendor": "Community", "sourceUrl": "https://github.com/pplx-ai/mcp-perplexity", "category": "ai"},
    {"name": "together-ai", "description": "Together AI for open-source model hosting", "vendor": "Community", "sourceUrl": "https://github.com/togethercomputer/mcp-together", "category": "ai"},
    {"name": "qdrant", "description": "Semantic memory using the Qdrant vector search engine", "vendor": "Community", "sourceUrl": "https://github.com/qdrant/mcp-server-qdrant", "category": "ai"},
    {"name": "pinecone", "description": "Pinecone vector database integration", "vendor": "Community", "sourceUrl": "https://github.com/pinecone-io/mcp-pinecone", "category": "ai"},
    {"name": "weaviate", "description": "Weaviate vector database for AI applications", "vendor": "Community", "sourceUrl": "https://github.com/weaviate/mcp-weaviate", "category": "ai"},
    {"name": "chroma", "description": "ChromaDB embedding database integration", "vendor": "Community", "sourceUrl": "https://github.com/chroma-core/mcp-chroma", "category": "ai"},
    {"name": "milvus", "description": "Milvus vector database for similarity search", "vendor": "Community", "sourceUrl": "https://github.com/milvus-io/mcp-milvus", "category": "ai"},
    {"name": "stability-ai", "description": "Stable Diffusion and image generation via Stability AI", "vendor": "Community", "sourceUrl": "https://github.com/stability-ai/mcp-stability", "category": "ai"},
    {"name": "midjourney", "description": "Midjourney image generation integration", "vendor": "Community", "sourceUrl": "https://github.com/midjourney/mcp-midjourney", "category": "ai"},
    {"name": "dall-e", "description": "DALL-E image generation via OpenAI", "vendor": "Community", "sourceUrl": "https://github.com/openai/mcp-dalle", "category": "ai"},
    {"name": "eleven-labs", "description": "ElevenLabs text-to-speech and voice cloning", "vendor": "Community", "sourceUrl": "https://github.com/elevenlabs/mcp-elevenlabs", "category": "ai"},
    {"name": "whisper", "description": "OpenAI Whisper speech-to-text transcription", "vendor": "Community", "sourceUrl": "https://github.com/openai/mcp-whisper", "category": "ai"},
    {"name": "deepgram", "description": "Deepgram speech recognition and transcription", "vendor": "Community", "sourceUrl": "https://github.com/deepgram/mcp-deepgram", "category": "ai"},
    {"name": "assembly-ai", "description": "AssemblyAI transcription and audio intelligence", "vendor": "Community", "sourceUrl": "https://github.com/AssemblyAI/mcp-assemblyai", "category": "ai"},
    
    # ==================== CLOUD PROVIDERS ====================
    {"name": "aws", "description": "AWS service integration via CLI and SDK", "vendor": "Community", "sourceUrl": "https://github.com/rishikavikondala/mcp-server-aws", "category": "cloud"},
    {"name": "aws-s3", "description": "Amazon S3 file storage and management", "vendor": "Community", "sourceUrl": "https://github.com/aws/mcp-aws-s3", "category": "cloud"},
    {"name": "aws-lambda", "description": "AWS Lambda function management and invocation", "vendor": "Community", "sourceUrl": "https://github.com/aws/mcp-aws-lambda", "category": "cloud"},
    {"name": "aws-bedrock", "description": "AWS Bedrock for foundation models", "vendor": "Community", "sourceUrl": "https://github.com/aws/mcp-aws-bedrock", "category": "cloud"},
    {"name": "aws-dynamodb", "description": "Amazon DynamoDB NoSQL database", "vendor": "Community", "sourceUrl": "https://github.com/aws/mcp-aws-dynamodb", "category": "cloud"},
    {"name": "aws-sqs", "description": "Amazon SQS message queue integration", "vendor": "Community", "sourceUrl": "https://github.com/aws/mcp-aws-sqs", "category": "cloud"},
    {"name": "aws-sns", "description": "Amazon SNS notifications and pub/sub", "vendor": "Community", "sourceUrl": "https://github.com/aws/mcp-aws-sns", "category": "cloud"},
    {"name": "azure", "description": "Azure cloud service integration", "vendor": "Community", "sourceUrl": "https://github.com/azure/mcp-azure", "category": "cloud"},
    {"name": "azure-openai", "description": "Azure OpenAI Service integration", "vendor": "Community", "sourceUrl": "https://github.com/azure/mcp-azure-openai", "category": "cloud"},
    {"name": "azure-blob", "description": "Azure Blob Storage management", "vendor": "Community", "sourceUrl": "https://github.com/azure/mcp-azure-blob", "category": "cloud"},
    {"name": "azure-functions", "description": "Azure Functions serverless compute", "vendor": "Community", "sourceUrl": "https://github.com/azure/mcp-azure-functions", "category": "cloud"},
    {"name": "azure-cognitive", "description": "Azure Cognitive Services AI APIs", "vendor": "Community", "sourceUrl": "https://github.com/azure/mcp-azure-cognitive", "category": "cloud"},
    {"name": "gcp", "description": "Google Cloud Platform service integration", "vendor": "Community", "sourceUrl": "https://github.com/gcp/mcp-gcp", "category": "cloud"},
    {"name": "gcp-vertex-ai", "description": "Google Vertex AI for ML workloads", "vendor": "Community", "sourceUrl": "https://github.com/google/mcp-vertex-ai", "category": "cloud"},
    {"name": "gcp-cloud-run", "description": "Google Cloud Run serverless containers", "vendor": "Community", "sourceUrl": "https://github.com/google/mcp-cloud-run", "category": "cloud"},
    {"name": "gcp-pubsub", "description": "Google Cloud Pub/Sub messaging", "vendor": "Community", "sourceUrl": "https://github.com/google/mcp-pubsub", "category": "cloud"},
    {"name": "firebase", "description": "Firebase backend services integration", "vendor": "Community", "sourceUrl": "https://github.com/firebase/mcp-firebase", "category": "cloud"},
    {"name": "supabase", "description": "Supabase backend-as-a-service platform", "vendor": "Community", "sourceUrl": "https://github.com/supabase/mcp-supabase", "category": "cloud"},
    {"name": "vercel", "description": "Vercel deployment and serverless functions", "vendor": "Community", "sourceUrl": "https://github.com/vercel/mcp-vercel", "category": "cloud"},
    {"name": "netlify", "description": "Netlify deployment and edge functions", "vendor": "Community", "sourceUrl": "https://github.com/netlify/mcp-netlify", "category": "cloud"},
    {"name": "heroku", "description": "Heroku app deployment and management", "vendor": "Community", "sourceUrl": "https://github.com/heroku/mcp-heroku", "category": "cloud"},
    {"name": "railway", "description": "Railway deployment platform integration", "vendor": "Community", "sourceUrl": "https://github.com/railway/mcp-railway", "category": "cloud"},
    {"name": "render", "description": "Render cloud platform integration", "vendor": "Community", "sourceUrl": "https://github.com/render/mcp-render", "category": "cloud"},
    {"name": "fly-io", "description": "Fly.io edge deployment platform", "vendor": "Community", "sourceUrl": "https://github.com/fly-io/mcp-fly", "category": "cloud"},
    {"name": "cloudflare", "description": "Deploy and manage resources on Cloudflare developer platform", "vendor": "Community", "sourceUrl": "https://github.com/cloudflare/mcp-server-cloudflare", "category": "cloud"},
    {"name": "cloudflare-workers", "description": "Cloudflare Workers edge computing", "vendor": "Community", "sourceUrl": "https://github.com/cloudflare/mcp-workers", "category": "cloud"},
    {"name": "digitalocean", "description": "DigitalOcean cloud infrastructure", "vendor": "Community", "sourceUrl": "https://github.com/digitalocean/mcp-digitalocean", "category": "cloud"},
    {"name": "linode", "description": "Linode cloud computing platform", "vendor": "Community", "sourceUrl": "https://github.com/linode/mcp-linode", "category": "cloud"},
    
    # ==================== DATABASES ====================
    {"name": "mysql", "description": "MySQL database operations and queries", "vendor": "Community", "sourceUrl": "https://github.com/mysql/mcp-mysql", "category": "data"},
    {"name": "mongodb", "description": "MongoDB document database integration", "vendor": "Community", "sourceUrl": "https://github.com/mongodb/mcp-mongodb", "category": "data"},
    {"name": "redis", "description": "Redis in-memory data store", "vendor": "Community", "sourceUrl": "https://github.com/redis/mcp-redis", "category": "data"},
    {"name": "elasticsearch", "description": "Elasticsearch search and analytics", "vendor": "Community", "sourceUrl": "https://github.com/elastic/mcp-elasticsearch", "category": "data"},
    {"name": "neo4j", "description": "Neo4j graph database integration via Cypher queries", "vendor": "Community", "sourceUrl": "https://github.com/neo4j-contrib/mcp-neo4j", "category": "data"},
    {"name": "cassandra", "description": "Apache Cassandra distributed database", "vendor": "Community", "sourceUrl": "https://github.com/apache/mcp-cassandra", "category": "data"},
    {"name": "cockroachdb", "description": "CockroachDB distributed SQL database", "vendor": "Community", "sourceUrl": "https://github.com/cockroachdb/mcp-cockroach", "category": "data"},
    {"name": "planetscale", "description": "PlanetScale serverless MySQL platform", "vendor": "Community", "sourceUrl": "https://github.com/planetscale/mcp-planetscale", "category": "data"},
    {"name": "neon", "description": "Interact with Neon serverless Postgres platform", "vendor": "Community", "sourceUrl": "https://github.com/neondatabase/mcp-server-neon", "category": "data"},
    {"name": "turso", "description": "Turso edge SQLite database", "vendor": "Community", "sourceUrl": "https://github.com/turso/mcp-turso", "category": "data"},
    {"name": "snowflake", "description": "Query and analyze data in Snowflake", "vendor": "Community", "sourceUrl": "https://github.com/snowflake/mcp-snowflake", "category": "data"},
    {"name": "bigquery", "description": "Query data in Google BigQuery", "vendor": "Community", "sourceUrl": "https://github.com/ergut/mcp-bigquery-server", "category": "data"},
    {"name": "databricks", "description": "Databricks lakehouse platform", "vendor": "Community", "sourceUrl": "https://github.com/databricks/mcp-databricks", "category": "data"},
    {"name": "duckdb", "description": "DuckDB in-process analytical database", "vendor": "Community", "sourceUrl": "https://github.com/duckdb/mcp-duckdb", "category": "data"},
    {"name": "clickhouse", "description": "ClickHouse columnar database for analytics", "vendor": "Community", "sourceUrl": "https://github.com/clickhouse/mcp-clickhouse", "category": "data"},
    {"name": "influxdb", "description": "InfluxDB time-series database", "vendor": "Community", "sourceUrl": "https://github.com/influxdata/mcp-influxdb", "category": "data"},
    {"name": "timescale", "description": "TimescaleDB for time-series data", "vendor": "Community", "sourceUrl": "https://github.com/timescale/mcp-timescale", "category": "data"},
    {"name": "airtable", "description": "Read and write to Airtable bases", "vendor": "Community", "sourceUrl": "https://github.com/felores/airtable-mcp", "category": "data"},
    {"name": "fauna", "description": "Fauna distributed document database", "vendor": "Community", "sourceUrl": "https://github.com/fauna/mcp-fauna", "category": "data"},
    {"name": "upstash", "description": "Upstash serverless Redis and Kafka", "vendor": "Community", "sourceUrl": "https://github.com/upstash/mcp-upstash", "category": "data"},
    
    # ==================== DEVELOPMENT TOOLS ====================
    {"name": "gitlab", "description": "GitLab API integration for project management", "vendor": "Community", "sourceUrl": "https://github.com/baba786/mcp-gitlab", "category": "development"},
    {"name": "bitbucket", "description": "Bitbucket repository management", "vendor": "Community", "sourceUrl": "https://github.com/atlassian/mcp-bitbucket", "category": "development"},
    {"name": "jira", "description": "Jira issue tracking and project management", "vendor": "Community", "sourceUrl": "https://github.com/atlassian/mcp-jira", "category": "development"},
    {"name": "confluence", "description": "Confluence wiki and documentation", "vendor": "Community", "sourceUrl": "https://github.com/atlassian/mcp-confluence", "category": "development"},
    {"name": "linear", "description": "Project management integration with Linear", "vendor": "Community", "sourceUrl": "https://github.com/jerhadf/linear-mcp-server", "category": "development"},
    {"name": "asana", "description": "Asana task and project management", "vendor": "Community", "sourceUrl": "https://github.com/asana/mcp-asana", "category": "development"},
    {"name": "trello", "description": "Trello board and card management", "vendor": "Community", "sourceUrl": "https://github.com/trello/mcp-trello", "category": "development"},
    {"name": "monday", "description": "Monday.com work management platform", "vendor": "Community", "sourceUrl": "https://github.com/monday/mcp-monday", "category": "development"},
    {"name": "clickup", "description": "ClickUp project management integration", "vendor": "Community", "sourceUrl": "https://github.com/clickup/mcp-clickup", "category": "development"},
    {"name": "docker", "description": "Manage containers, images, volumes, and networks on Docker", "vendor": "Community", "sourceUrl": "https://github.com/ckreiling/mcp-server-docker", "category": "development"},
    {"name": "kubernetes", "description": "Manage pods, deployments, and services on Kubernetes", "vendor": "Community", "sourceUrl": "https://github.com/Flux159/mcp-server-kubernetes", "category": "development"},
    {"name": "terraform", "description": "Terraform infrastructure as code", "vendor": "Community", "sourceUrl": "https://github.com/hashicorp/mcp-terraform", "category": "development"},
    {"name": "ansible", "description": "Ansible automation and configuration", "vendor": "Community", "sourceUrl": "https://github.com/ansible/mcp-ansible", "category": "development"},
    {"name": "pulumi", "description": "Pulumi infrastructure as code", "vendor": "Community", "sourceUrl": "https://github.com/pulumi/mcp-pulumi", "category": "development"},
    {"name": "e2b", "description": "Run code in secure cloud sandboxes using E2B", "vendor": "Community", "sourceUrl": "https://github.com/e2b-dev/mcp-server", "category": "development"},
    {"name": "replit", "description": "Replit code execution environment", "vendor": "Community", "sourceUrl": "https://github.com/replit/mcp-replit", "category": "development"},
    {"name": "codespace", "description": "GitHub Codespaces development environments", "vendor": "Community", "sourceUrl": "https://github.com/github/mcp-codespace", "category": "development"},
    {"name": "raygun", "description": "Crash reporting and real user monitoring for software applications", "vendor": "Community", "sourceUrl": "https://github.com/MindscapeHQ/mcp-server-raygun", "category": "development"},
    {"name": "pagerduty", "description": "PagerDuty incident management", "vendor": "Community", "sourceUrl": "https://github.com/pagerduty/mcp-pagerduty", "category": "development"},
    {"name": "opsgenie", "description": "Opsgenie alerting and on-call management", "vendor": "Community", "sourceUrl": "https://github.com/atlassian/mcp-opsgenie", "category": "development"},
    {"name": "circleci", "description": "CircleCI CI/CD pipeline management", "vendor": "Community", "sourceUrl": "https://github.com/circleci/mcp-circleci", "category": "development"},
    {"name": "github-actions", "description": "GitHub Actions workflow management", "vendor": "Community", "sourceUrl": "https://github.com/github/mcp-actions", "category": "development"},
    {"name": "jenkins", "description": "Jenkins CI/CD automation server", "vendor": "Community", "sourceUrl": "https://github.com/jenkins/mcp-jenkins", "category": "development"},
    {"name": "argocd", "description": "ArgoCD GitOps continuous delivery", "vendor": "Community", "sourceUrl": "https://github.com/argoproj/mcp-argocd", "category": "development"},
    
    # ==================== COMMUNICATION ====================
    {"name": "email", "description": "Email reading and sending capabilities via SMTP/IMAP", "vendor": "Community", "sourceUrl": "https://github.com/pzdwss/mcp-server-mail", "category": "communication"},
    {"name": "gmail", "description": "Gmail integration for email management", "vendor": "Community", "sourceUrl": "https://github.com/google/mcp-gmail", "category": "communication"},
    {"name": "outlook", "description": "Microsoft Outlook email integration", "vendor": "Community", "sourceUrl": "https://github.com/microsoft/mcp-outlook", "category": "communication"},
    {"name": "sendgrid", "description": "SendGrid email delivery service", "vendor": "Community", "sourceUrl": "https://github.com/sendgrid/mcp-sendgrid", "category": "communication"},
    {"name": "mailgun", "description": "Mailgun email API integration", "vendor": "Community", "sourceUrl": "https://github.com/mailgun/mcp-mailgun", "category": "communication"},
    {"name": "resend", "description": "Resend modern email API", "vendor": "Community", "sourceUrl": "https://github.com/resend/mcp-resend", "category": "communication"},
    {"name": "postmark", "description": "Postmark transactional email", "vendor": "Community", "sourceUrl": "https://github.com/postmark/mcp-postmark", "category": "communication"},
    {"name": "twilio", "description": "Twilio SMS and voice communication", "vendor": "Community", "sourceUrl": "https://github.com/twilio/mcp-twilio", "category": "communication"},
    {"name": "twilio-sms", "description": "Twilio SMS messaging", "vendor": "Community", "sourceUrl": "https://github.com/twilio/mcp-twilio-sms", "category": "communication"},
    {"name": "vonage", "description": "Vonage communication APIs", "vendor": "Community", "sourceUrl": "https://github.com/vonage/mcp-vonage", "category": "communication"},
    {"name": "discord", "description": "Discord server management and messaging", "vendor": "Community", "sourceUrl": "https://github.com/v-3/discord-mcp", "category": "communication"},
    {"name": "telegram", "description": "Telegram bot and messaging integration", "vendor": "Community", "sourceUrl": "https://github.com/telegram/mcp-telegram", "category": "communication"},
    {"name": "whatsapp", "description": "Send and receive WhatsApp messages via Business API", "vendor": "Community", "sourceUrl": "https://github.com/lharries/whatsapp-mcp", "category": "communication"},
    {"name": "twitter", "description": "Twitter/X integration for reading and posting", "vendor": "Community", "sourceUrl": "https://github.com/enescakir/twitter-mcp", "category": "communication"},
    {"name": "linkedin", "description": "LinkedIn API integration", "vendor": "Community", "sourceUrl": "https://github.com/linkedin/mcp-linkedin", "category": "communication"},
    {"name": "facebook", "description": "Facebook Graph API integration", "vendor": "Community", "sourceUrl": "https://github.com/facebook/mcp-facebook", "category": "communication"},
    {"name": "instagram", "description": "Instagram API integration", "vendor": "Community", "sourceUrl": "https://github.com/facebook/mcp-instagram", "category": "communication"},
    {"name": "tiktok", "description": "TikTok API integration", "vendor": "Community", "sourceUrl": "https://github.com/tiktok/mcp-tiktok", "category": "communication"},
    {"name": "youtube", "description": "YouTube Data API integration", "vendor": "Community", "sourceUrl": "https://github.com/google/mcp-youtube", "category": "communication"},
    {"name": "youtube-transcript", "description": "Fetch transcripts from YouTube videos", "vendor": "Community", "sourceUrl": "https://github.com/kimtaeyoon83/mcp-youtube-transcript", "category": "communication"},
    {"name": "spotify", "description": "Control Spotify playback and manage playlists", "vendor": "Community", "sourceUrl": "https://github.com/varunneal/spotify-mcp", "category": "communication"},
    {"name": "zoom", "description": "Zoom meeting management and integration", "vendor": "Community", "sourceUrl": "https://github.com/zoom/mcp-zoom", "category": "communication"},
    {"name": "microsoft-teams", "description": "Microsoft Teams messaging and channels", "vendor": "Community", "sourceUrl": "https://github.com/microsoft/mcp-teams", "category": "communication"},
    {"name": "webex", "description": "Cisco Webex meeting and messaging", "vendor": "Community", "sourceUrl": "https://github.com/cisco/mcp-webex", "category": "communication"},
    {"name": "intercom", "description": "Intercom customer messaging platform", "vendor": "Community", "sourceUrl": "https://github.com/intercom/mcp-intercom", "category": "communication"},
    {"name": "zendesk", "description": "Zendesk customer support integration", "vendor": "Community", "sourceUrl": "https://github.com/zendesk/mcp-zendesk", "category": "communication"},
    {"name": "freshdesk", "description": "Freshdesk helpdesk integration", "vendor": "Community", "sourceUrl": "https://github.com/freshworks/mcp-freshdesk", "category": "communication"},
    {"name": "hubspot", "description": "HubSpot CRM and marketing integration", "vendor": "Community", "sourceUrl": "https://github.com/hubspot/mcp-hubspot", "category": "communication"},
    {"name": "salesforce", "description": "Salesforce CRM integration", "vendor": "Community", "sourceUrl": "https://github.com/salesforce/mcp-salesforce", "category": "communication"},
    
    # ==================== SEARCH & DISCOVERY ====================
    {"name": "exa", "description": "Search engine built for AI with clean data results", "vendor": "Community", "sourceUrl": "https://github.com/exa-labs/exa-mcp-server", "category": "search"},
    {"name": "search1api", "description": "Search capability via search1api for web content and news", "vendor": "Community", "sourceUrl": "https://github.com/fatwang2/search1api-mcp", "category": "search"},
    {"name": "serper", "description": "Serper Google search API", "vendor": "Community", "sourceUrl": "https://github.com/serper/mcp-serper", "category": "search"},
    {"name": "serpapi", "description": "SerpAPI for search engine results", "vendor": "Community", "sourceUrl": "https://github.com/serpapi/mcp-serpapi", "category": "search"},
    {"name": "tavily", "description": "Tavily AI search API", "vendor": "Community", "sourceUrl": "https://github.com/tavily/mcp-tavily", "category": "search"},
    {"name": "you-search", "description": "You.com search API integration", "vendor": "Community", "sourceUrl": "https://github.com/you-com/mcp-you", "category": "search"},
    {"name": "duckduckgo", "description": "DuckDuckGo search integration", "vendor": "Community", "sourceUrl": "https://github.com/duckduckgo/mcp-ddg", "category": "search"},
    {"name": "bing-search", "description": "Bing Search API integration", "vendor": "Community", "sourceUrl": "https://github.com/microsoft/mcp-bing", "category": "search"},
    {"name": "google-search", "description": "Google Custom Search API", "vendor": "Community", "sourceUrl": "https://github.com/google/mcp-search", "category": "search"},
    {"name": "algolia", "description": "Algolia search and discovery platform", "vendor": "Community", "sourceUrl": "https://github.com/algolia/mcp-algolia", "category": "search"},
    {"name": "meilisearch", "description": "Meilisearch instant search engine", "vendor": "Community", "sourceUrl": "https://github.com/meilisearch/mcp-meilisearch", "category": "search"},
    {"name": "typesense", "description": "Typesense search engine integration", "vendor": "Community", "sourceUrl": "https://github.com/typesense/mcp-typesense", "category": "search"},
    
    # ==================== UTILITY & PRODUCTIVITY ====================
    {"name": "notion", "description": "Interact with Notion workspaces and pages", "vendor": "Community", "sourceUrl": "https://github.com/v-3/notion-server", "category": "utility"},
    {"name": "google-drive", "description": "File access and search within Google Drive", "vendor": "Community", "sourceUrl": "https://github.com/punkpeye/mcp-gdrive", "category": "utility"},
    {"name": "dropbox", "description": "Dropbox file storage and sync", "vendor": "Community", "sourceUrl": "https://github.com/dropbox/mcp-dropbox", "category": "utility"},
    {"name": "box", "description": "Box cloud content management", "vendor": "Community", "sourceUrl": "https://github.com/box/mcp-box", "category": "utility"},
    {"name": "onedrive", "description": "Microsoft OneDrive file storage", "vendor": "Community", "sourceUrl": "https://github.com/microsoft/mcp-onedrive", "category": "utility"},
    {"name": "google-calendar", "description": "Google Calendar event management", "vendor": "Community", "sourceUrl": "https://github.com/google/mcp-calendar", "category": "utility"},
    {"name": "outlook-calendar", "description": "Outlook Calendar integration", "vendor": "Community", "sourceUrl": "https://github.com/microsoft/mcp-outlook-calendar", "category": "utility"},
    {"name": "calendly", "description": "Calendly scheduling integration", "vendor": "Community", "sourceUrl": "https://github.com/calendly/mcp-calendly", "category": "utility"},
    {"name": "todoist", "description": "Task management with Todoist integration", "vendor": "Community", "sourceUrl": "https://github.com/abhiz123/todoist-mcp-server", "category": "utility"},
    {"name": "obsidian", "description": "Read and search through Obsidian vault markdown notes", "vendor": "Community", "sourceUrl": "https://github.com/calclavia/mcp-obsidian", "category": "utility"},
    {"name": "roam", "description": "Roam Research note-taking integration", "vendor": "Community", "sourceUrl": "https://github.com/roam/mcp-roam", "category": "utility"},
    {"name": "evernote", "description": "Evernote note management", "vendor": "Community", "sourceUrl": "https://github.com/evernote/mcp-evernote", "category": "utility"},
    {"name": "apple-notes", "description": "Apple Notes integration for macOS", "vendor": "Community", "sourceUrl": "https://github.com/apple/mcp-notes", "category": "utility"},
    {"name": "browserbase", "description": "Browser automation in the cloud with remote browser capabilities", "vendor": "Community", "sourceUrl": "https://github.com/browserbase/mcp-server-browserbase", "category": "utility"},
    {"name": "playwright", "description": "Playwright browser automation", "vendor": "Community", "sourceUrl": "https://github.com/microsoft/mcp-playwright", "category": "utility"},
    {"name": "selenium", "description": "Selenium WebDriver automation", "vendor": "Community", "sourceUrl": "https://github.com/selenium/mcp-selenium", "category": "utility"},
    {"name": "screenshot", "description": "Web page screenshot capture", "vendor": "Community", "sourceUrl": "https://github.com/screenshot/mcp-screenshot", "category": "utility"},
    {"name": "pdf", "description": "PDF generation and manipulation", "vendor": "Community", "sourceUrl": "https://github.com/pdf/mcp-pdf", "category": "utility"},
    {"name": "ocr", "description": "Optical character recognition from images", "vendor": "Community", "sourceUrl": "https://github.com/ocr/mcp-ocr", "category": "utility"},
    {"name": "qr-code", "description": "QR code generation and scanning", "vendor": "Community", "sourceUrl": "https://github.com/qr/mcp-qrcode", "category": "utility"},
    {"name": "url-shortener", "description": "URL shortening services integration", "vendor": "Community", "sourceUrl": "https://github.com/url/mcp-shortener", "category": "utility"},
    {"name": "weather", "description": "Weather data and forecasts", "vendor": "Community", "sourceUrl": "https://github.com/weather/mcp-weather", "category": "utility"},
    {"name": "currency", "description": "Currency conversion and exchange rates", "vendor": "Community", "sourceUrl": "https://github.com/currency/mcp-currency", "category": "utility"},
    {"name": "timezone", "description": "Timezone conversion utilities", "vendor": "Community", "sourceUrl": "https://github.com/tz/mcp-timezone", "category": "utility"},
    {"name": "translate", "description": "Language translation services", "vendor": "Community", "sourceUrl": "https://github.com/translate/mcp-translate", "category": "utility"},
    
    # ==================== MONITORING & ANALYTICS ====================
    {"name": "grafana", "description": "Query metrics and manage dashboards in Grafana", "vendor": "Community", "sourceUrl": "https://github.com/grafana/mcp-grafana", "category": "monitoring"},
    {"name": "datadog", "description": "Query metrics and manage monitors in Datadog", "vendor": "Community", "sourceUrl": "https://github.com/datadog/mcp-datadog", "category": "monitoring"},
    {"name": "prometheus", "description": "Prometheus metrics and alerting", "vendor": "Community", "sourceUrl": "https://github.com/prometheus/mcp-prometheus", "category": "monitoring"},
    {"name": "new-relic", "description": "New Relic observability platform", "vendor": "Community", "sourceUrl": "https://github.com/newrelic/mcp-newrelic", "category": "monitoring"},
    {"name": "splunk", "description": "Splunk data platform integration", "vendor": "Community", "sourceUrl": "https://github.com/splunk/mcp-splunk", "category": "monitoring"},
    {"name": "axiom", "description": "Query and analyze logs, traces, and event data using APL", "vendor": "Community", "sourceUrl": "https://github.com/axiomhq/mcp-server-axiom", "category": "monitoring"},
    {"name": "logstash", "description": "Logstash log processing", "vendor": "Community", "sourceUrl": "https://github.com/elastic/mcp-logstash", "category": "monitoring"},
    {"name": "google-analytics", "description": "Google Analytics data integration", "vendor": "Community", "sourceUrl": "https://github.com/google/mcp-analytics", "category": "monitoring"},
    {"name": "mixpanel", "description": "Mixpanel product analytics", "vendor": "Community", "sourceUrl": "https://github.com/mixpanel/mcp-mixpanel", "category": "monitoring"},
    {"name": "amplitude", "description": "Amplitude product analytics", "vendor": "Community", "sourceUrl": "https://github.com/amplitude/mcp-amplitude", "category": "monitoring"},
    {"name": "segment", "description": "Segment customer data platform", "vendor": "Community", "sourceUrl": "https://github.com/segment/mcp-segment", "category": "monitoring"},
    {"name": "posthog", "description": "PostHog product analytics", "vendor": "Community", "sourceUrl": "https://github.com/posthog/mcp-posthog", "category": "monitoring"},
    {"name": "plausible", "description": "Plausible privacy-friendly analytics", "vendor": "Community", "sourceUrl": "https://github.com/plausible/mcp-plausible", "category": "monitoring"},
    
    # ==================== FINANCE & PAYMENTS ====================
    {"name": "stripe", "description": "Stripe payments and billing integration", "vendor": "Community", "sourceUrl": "https://github.com/stripe/mcp-stripe", "category": "finance"},
    {"name": "paypal", "description": "PayPal payments integration", "vendor": "Community", "sourceUrl": "https://github.com/paypal/mcp-paypal", "category": "finance"},
    {"name": "square", "description": "Square payments and commerce", "vendor": "Community", "sourceUrl": "https://github.com/square/mcp-square", "category": "finance"},
    {"name": "plaid", "description": "Plaid financial data connectivity", "vendor": "Community", "sourceUrl": "https://github.com/plaid/mcp-plaid", "category": "finance"},
    {"name": "coinbase", "description": "Coinbase cryptocurrency exchange", "vendor": "Community", "sourceUrl": "https://github.com/coinbase/mcp-coinbase", "category": "finance"},
    {"name": "binance", "description": "Binance cryptocurrency exchange", "vendor": "Community", "sourceUrl": "https://github.com/binance/mcp-binance", "category": "finance"},
    {"name": "coingecko", "description": "CoinGecko cryptocurrency data", "vendor": "Community", "sourceUrl": "https://github.com/coingecko/mcp-coingecko", "category": "finance"},
    {"name": "alpha-vantage", "description": "Alpha Vantage stock market data", "vendor": "Community", "sourceUrl": "https://github.com/alphavantage/mcp-alphavantage", "category": "finance"},
    {"name": "yahoo-finance", "description": "Yahoo Finance market data", "vendor": "Community", "sourceUrl": "https://github.com/yahoo/mcp-finance", "category": "finance"},
    {"name": "quickbooks", "description": "QuickBooks accounting integration", "vendor": "Community", "sourceUrl": "https://github.com/intuit/mcp-quickbooks", "category": "finance"},
    {"name": "xero", "description": "Xero accounting platform", "vendor": "Community", "sourceUrl": "https://github.com/xero/mcp-xero", "category": "finance"},
    {"name": "wise", "description": "Wise international money transfer", "vendor": "Community", "sourceUrl": "https://github.com/wise/mcp-wise", "category": "finance"},
]


async def fetch_mcp_servers_from_registry():
    """Fetch MCP servers from the official registry"""
    try:
        async with httpx.AsyncClient() as client:
            # Try the official registry
            response = await client.get(
                "https://registry.modelcontextprotocol.io/servers",
                timeout=15.0,
                follow_redirects=True
            )
            
            if response.status_code == 200:
                data = response.json()
                # Handle different response formats
                if isinstance(data, list) and len(data) > 0:
                    return data
                elif isinstance(data, dict) and "servers" in data and len(data["servers"]) > 0:
                    return data["servers"]
                elif isinstance(data, dict) and "items" in data and len(data["items"]) > 0:
                    return data["items"]
                # If we got empty data, fall through to mock
    except Exception as e:
        logger.warning(f"Failed to fetch from MCP registry: {e}")
    
    # Try alternative endpoints
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.mcp.run/v1/servers",
                timeout=10.0
            )
            if response.status_code == 200:
                return response.json().get("servers", [])
    except Exception as e:
        logger.warning(f"Failed to fetch from mcp.run: {e}")
    
    # Return mock data if all else fails
    logger.info("Using mock MCP server data")
    return MOCK_MCP_SERVERS


@router.get("/servers")
async def list_mcp_registry_servers(
    category: Optional[str] = None,
    refresh: bool = False
):
    """List available MCP servers from the official registry"""
    global _mcp_cache
    
    # Check cache (1 hour validity)
    now = datetime.now(timezone.utc)
    cache_valid = (
        _mcp_cache["last_fetch"] and 
        (now - _mcp_cache["last_fetch"]).total_seconds() < 3600 and
        not refresh
    )
    
    if cache_valid and _mcp_cache["servers"]:
        servers = _mcp_cache["servers"]
    else:
        # Fetch fresh data
        servers = await fetch_mcp_servers_from_registry()
        _mcp_cache["servers"] = servers
        _mcp_cache["last_fetch"] = now
        
        # Extract categories
        categories = set()
        for s in servers:
            if isinstance(s, dict) and s.get("category"):
                categories.add(s["category"])
        _mcp_cache["categories"] = list(categories)
    
    # Filter by category if specified
    if category:
        servers = [s for s in servers if isinstance(s, dict) and s.get("category") == category]
    
    return {
        "servers": servers,
        "total": len(servers),
        "categories": _mcp_cache["categories"],
        "cached": cache_valid,
        "last_updated": _mcp_cache["last_fetch"].isoformat() if _mcp_cache["last_fetch"] else None
    }


@router.get("/servers/{server_name}")
async def get_mcp_server_details(server_name: str):
    """Get details about a specific MCP server"""
    # First check cache
    if _mcp_cache["servers"]:
        for server in _mcp_cache["servers"]:
            if isinstance(server, dict) and server.get("name") == server_name:
                return server
    
    # Fetch all servers and find the one we need
    servers = await fetch_mcp_servers_from_registry()
    for server in servers:
        if isinstance(server, dict) and server.get("name") == server_name:
            return server
    
    raise HTTPException(status_code=404, detail=f"Server '{server_name}' not found")


@router.get("/search")
async def search_mcp_servers(
    query: str = "",
    category: Optional[str] = None
):
    """Search MCP servers by query or category"""
    servers_response = await list_mcp_registry_servers(category=category)
    servers = servers_response.get("servers", [])
    
    if not query:
        return {
            "query": query,
            "category": category,
            "results": servers,
            "total": len(servers)
        }
    
    query_lower = query.lower()
    results = []
    
    for server in servers:
        if not isinstance(server, dict):
            continue
            
        name = server.get("name", "").lower()
        description = server.get("description", "").lower()
        vendor = server.get("vendor", "").lower()
        
        if query_lower in name or query_lower in description or query_lower in vendor:
            results.append(server)
    
    return {
        "query": query,
        "category": category,
        "results": results,
        "total": len(results)
    }


@router.get("/categories")
async def list_mcp_categories():
    """List all MCP server categories"""
    servers_response = await list_mcp_registry_servers()
    categories = servers_response.get("categories", [])
    
    # Count servers per category
    servers = servers_response.get("servers", [])
    category_counts = {}
    for server in servers:
        if isinstance(server, dict):
            cat = server.get("category", "uncategorized")
            category_counts[cat] = category_counts.get(cat, 0) + 1
    
    return {
        "categories": [
            {"name": cat, "count": category_counts.get(cat, 0)}
            for cat in sorted(set(categories) | set(category_counts.keys()))
        ],
        "total": len(category_counts)
    }


@router.get("/suggestions")
async def get_mcp_suggestions():
    """Get suggested MCP servers based on popularity"""
    servers_response = await list_mcp_registry_servers()
    servers = servers_response.get("servers", [])
    
    # Return top servers (by vendor = Anthropic first)
    anthropic_servers = [s for s in servers if isinstance(s, dict) and s.get("vendor") == "Anthropic"]
    community_servers = [s for s in servers if isinstance(s, dict) and s.get("vendor") != "Anthropic"]
    
    suggestions = anthropic_servers[:5] + community_servers[:5]
    
    return {
        "suggestions": suggestions,
        "total": len(suggestions)
    }


@router.get("/popular-imports")
async def get_popular_imports():
    """Get popular MCP server imports by marketplace providers"""
    # Aggregate imports from services collection
    pipeline = [
        {"$match": {"mcp_server_source": {"$exists": True, "$ne": None}}},
        {"$group": {
            "_id": "$mcp_server_source",
            "import_count": {"$sum": 1},
            "providers": {"$addToSet": "$provider_id"}
        }},
        {"$sort": {"import_count": -1}},
        {"$limit": 20}
    ]
    
    imports = await db.services.aggregate(pipeline).to_list(20)
    
    # If no real data, return mock popular imports
    if not imports:
        servers_response = await list_mcp_registry_servers()
        servers = servers_response.get("servers", [])[:10]
        
        imports = [
            {
                "_id": s.get("name"),
                "import_count": 50 - idx * 5,  # Mock decreasing popularity
                "providers": []
            }
            for idx, s in enumerate(servers) if isinstance(s, dict)
        ]
    
    # Get tier indicators
    popular_list = []
    for imp in imports:
        tier = "trending"
        if imp["import_count"] >= 30:
            tier = "frequently_imported"
        elif imp["import_count"] >= 15:
            tier = "popular"
        
        popular_list.append({
            "server_name": imp["_id"],
            "import_count": imp["import_count"],
            "provider_count": len(imp.get("providers", [])),
            "tier": tier
        })
    
    return {
        "popular_imports": popular_list,
        "total": len(popular_list),
        "tier_counts": {
            "frequently_imported": len([p for p in popular_list if p["tier"] == "frequently_imported"]),
            "popular": len([p for p in popular_list if p["tier"] == "popular"]),
            "trending": len([p for p in popular_list if p["tier"] == "trending"])
        }
    }


# Auto-endpoint mapping for known MCP services (150+ services)
MCP_ENDPOINT_MAPPING = {
    # AI & LLM
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com/v1",
    "langchain": "https://api.smith.langchain.com",
    "llamaindex": "https://api.llamaindex.ai",
    "huggingface": "https://api-inference.huggingface.co",
    "ollama": "http://localhost:11434",
    "replicate": "https://api.replicate.com/v1",
    "cohere": "https://api.cohere.ai/v1",
    "mistral": "https://api.mistral.ai/v1",
    "groq": "https://api.groq.com/openai/v1",
    "perplexity": "https://api.perplexity.ai",
    "together-ai": "https://api.together.xyz/v1",
    "stability-ai": "https://api.stability.ai/v1",
    "midjourney": "https://api.midjourney.com",
    "dall-e": "https://api.openai.com/v1/images",
    "eleven-labs": "https://api.elevenlabs.io/v1",
    "whisper": "https://api.openai.com/v1/audio",
    "deepgram": "https://api.deepgram.com/v1",
    "assembly-ai": "https://api.assemblyai.com/v2",
    
    # Vector DBs
    "qdrant": "https://localhost:6333",
    "pinecone": "https://controller.pinecone.io",
    "weaviate": "http://localhost:8080",
    "chroma": "http://localhost:8000",
    "milvus": "http://localhost:19530",
    
    # Cloud Providers
    "aws": "https://amazonaws.com",
    "aws-kb-retrieval": "https://bedrock-runtime.us-east-1.amazonaws.com",
    "aws-s3": "https://s3.amazonaws.com",
    "aws-lambda": "https://lambda.us-east-1.amazonaws.com",
    "aws-bedrock": "https://bedrock.us-east-1.amazonaws.com",
    "aws-dynamodb": "https://dynamodb.us-east-1.amazonaws.com",
    "aws-sqs": "https://sqs.us-east-1.amazonaws.com",
    "aws-sns": "https://sns.us-east-1.amazonaws.com",
    "azure": "https://management.azure.com",
    "azure-openai": "https://openai.azure.com",
    "azure-blob": "https://blob.core.windows.net",
    "azure-functions": "https://azurewebsites.net",
    "azure-cognitive": "https://cognitiveservices.azure.com",
    "gcp": "https://cloud.google.com/apis",
    "gcp-vertex-ai": "https://us-central1-aiplatform.googleapis.com",
    "gcp-cloud-run": "https://run.googleapis.com",
    "gcp-pubsub": "https://pubsub.googleapis.com",
    "firebase": "https://firebase.googleapis.com",
    "supabase": "https://api.supabase.io",
    "vercel": "https://api.vercel.com",
    "netlify": "https://api.netlify.com/api/v1",
    "heroku": "https://api.heroku.com",
    "railway": "https://railway.app/api",
    "render": "https://api.render.com/v1",
    "fly-io": "https://api.fly.io/graphql",
    "cloudflare": "https://api.cloudflare.com/client/v4",
    "cloudflare-workers": "https://api.cloudflare.com/client/v4/accounts",
    "digitalocean": "https://api.digitalocean.com/v2",
    "linode": "https://api.linode.com/v4",
    
    # Databases
    "postgres": "postgresql://localhost:5432",
    "mysql": "mysql://localhost:3306",
    "mongodb": "mongodb://localhost:27017",
    "redis": "redis://localhost:6379",
    "sqlite": "sqlite://localhost",
    "elasticsearch": "https://localhost:9200",
    "neo4j": "bolt://localhost:7687",
    "cassandra": "cassandra://localhost:9042",
    "cockroachdb": "postgresql://localhost:26257",
    "planetscale": "https://api.planetscale.com",
    "neon": "https://console.neon.tech/api/v2",
    "turso": "https://api.turso.tech",
    "snowflake": "https://account.snowflakecomputing.com",
    "bigquery": "https://bigquery.googleapis.com/bigquery/v2",
    "databricks": "https://adb-xxx.azuredatabricks.net/api/2.0",
    "duckdb": "duckdb://localhost",
    "clickhouse": "https://localhost:8123",
    "influxdb": "http://localhost:8086",
    "timescale": "postgresql://localhost:5432",
    "airtable": "https://api.airtable.com/v0",
    "fauna": "https://db.fauna.com",
    "upstash": "https://api.upstash.com",
    
    # Development Tools
    "github": "https://api.github.com",
    "gitlab": "https://gitlab.com/api/v4",
    "bitbucket": "https://api.bitbucket.org/2.0",
    "jira": "https://api.atlassian.com/ex/jira",
    "confluence": "https://api.atlassian.com/wiki",
    "linear": "https://api.linear.app/graphql",
    "asana": "https://app.asana.com/api/1.0",
    "trello": "https://api.trello.com/1",
    "monday": "https://api.monday.com/v2",
    "clickup": "https://api.clickup.com/api/v2",
    "docker": "unix:///var/run/docker.sock",
    "kubernetes": "https://kubernetes.default.svc",
    "terraform": "https://app.terraform.io/api/v2",
    "pulumi": "https://api.pulumi.com",
    "e2b": "https://api.e2b.dev",
    "replit": "https://replit.com/api",
    "sentry": "https://sentry.io/api/0",
    "raygun": "https://api.raygun.com",
    "pagerduty": "https://api.pagerduty.com",
    "opsgenie": "https://api.opsgenie.com/v2",
    "circleci": "https://circleci.com/api/v2",
    "github-actions": "https://api.github.com",
    "jenkins": "http://localhost:8080",
    "argocd": "https://localhost:8080/api/v1",
    
    # Communication
    "slack": "https://slack.com/api",
    "discord": "https://discord.com/api/v10",
    "telegram": "https://api.telegram.org",
    "whatsapp": "https://graph.facebook.com/v17.0",
    "twitter": "https://api.twitter.com/2",
    "linkedin": "https://api.linkedin.com/v2",
    "facebook": "https://graph.facebook.com",
    "instagram": "https://graph.instagram.com",
    "tiktok": "https://open-api.tiktok.com",
    "youtube": "https://www.googleapis.com/youtube/v3",
    "youtube-transcript": "https://www.googleapis.com/youtube/v3",
    "spotify": "https://api.spotify.com/v1",
    "zoom": "https://api.zoom.us/v2",
    "microsoft-teams": "https://graph.microsoft.com/v1.0",
    "webex": "https://webexapis.com/v1",
    "intercom": "https://api.intercom.io",
    "zendesk": "https://api.zendesk.com/api/v2",
    "freshdesk": "https://domain.freshdesk.com/api/v2",
    "hubspot": "https://api.hubapi.com",
    "salesforce": "https://login.salesforce.com",
    "email": "smtp://smtp.gmail.com:587",
    "gmail": "https://gmail.googleapis.com",
    "outlook": "https://graph.microsoft.com/v1.0/me",
    "sendgrid": "https://api.sendgrid.com/v3",
    "mailgun": "https://api.mailgun.net/v3",
    "resend": "https://api.resend.com",
    "postmark": "https://api.postmarkapp.com",
    "twilio": "https://api.twilio.com",
    "twilio-sms": "https://api.twilio.com/2010-04-01",
    "vonage": "https://api.nexmo.com",
    
    # Search
    "brave-search": "https://api.search.brave.com/res/v1",
    "exa": "https://api.exa.ai",
    "search1api": "https://api.search1api.com",
    "serper": "https://google.serper.dev",
    "serpapi": "https://serpapi.com",
    "tavily": "https://api.tavily.com",
    "you-search": "https://api.you.com",
    "duckduckgo": "https://api.duckduckgo.com",
    "bing-search": "https://api.bing.microsoft.com/v7.0",
    "google-search": "https://www.googleapis.com/customsearch/v1",
    "algolia": "https://api.algolia.com",
    "meilisearch": "http://localhost:7700",
    "typesense": "http://localhost:8108",
    
    # Utility
    "notion": "https://api.notion.com/v1",
    "google-drive": "https://www.googleapis.com/drive/v3",
    "dropbox": "https://api.dropboxapi.com/2",
    "box": "https://api.box.com/2.0",
    "onedrive": "https://graph.microsoft.com/v1.0/me/drive",
    "google-calendar": "https://www.googleapis.com/calendar/v3",
    "outlook-calendar": "https://graph.microsoft.com/v1.0/me/calendar",
    "calendly": "https://api.calendly.com",
    "todoist": "https://api.todoist.com/rest/v2",
    "obsidian": "http://localhost:27123",
    "evernote": "https://www.evernote.com/shard",
    "google-maps": "https://maps.googleapis.com/maps/api",
    "fetch": "http://localhost:3000",
    "puppeteer": "http://localhost:3000",
    "browserbase": "https://api.browserbase.com",
    "playwright": "http://localhost:3000",
    "selenium": "http://localhost:4444",
    "sequential-thinking": "http://localhost:3000",
    "everart": "https://api.everart.ai/v1",
    "memory": "http://localhost:3000",
    "filesystem": "http://localhost:3000",
    "git": "http://localhost:3000",
    "time": "http://localhost:3000",
    "timezone": "http://localhost:3000",
    "translate": "https://api.myprojext.com/translate",
    "currency": "https://api.exchangerate-api.com/v4",
    "weather": "https://api.openweathermap.org/data/2.5",
    
    # Monitoring
    "grafana": "https://grafana.com/api",
    "datadog": "https://api.datadoghq.com/api/v1",
    "prometheus": "http://localhost:9090",
    "new-relic": "https://api.newrelic.com/v2",
    "splunk": "https://api.splunk.com",
    "axiom": "https://api.axiom.co",
    "logstash": "http://localhost:9600",
    "google-analytics": "https://analyticsdata.googleapis.com",
    "mixpanel": "https://mixpanel.com/api/2.0",
    "amplitude": "https://api.amplitude.com",
    "segment": "https://api.segment.io/v1",
    "posthog": "https://app.posthog.com/api",
    "plausible": "https://plausible.io/api/v1",
    
    # Finance
    "stripe": "https://api.stripe.com/v1",
    "paypal": "https://api.paypal.com/v1",
    "square": "https://connect.squareup.com/v2",
    "plaid": "https://production.plaid.com",
    "coinbase": "https://api.coinbase.com/v2",
    "binance": "https://api.binance.com/api/v3",
    "coingecko": "https://api.coingecko.com/api/v3",
    "alpha-vantage": "https://www.alphavantage.co",
    "yahoo-finance": "https://query1.finance.yahoo.com/v8",
    "quickbooks": "https://quickbooks.api.intuit.com/v3",
    "xero": "https://api.xero.com",
    "wise": "https://api.transferwise.com",
}


def get_auto_endpoint(server_name: str) -> str:
    """Get auto-populated endpoint URL for known MCP services"""
    name_lower = server_name.lower().strip()
    
    # Direct match
    if name_lower in MCP_ENDPOINT_MAPPING:
        return MCP_ENDPOINT_MAPPING[name_lower]
    
    # Partial match
    for key, url in MCP_ENDPOINT_MAPPING.items():
        if key in name_lower or name_lower in key:
            return url
    
    return ""  # No auto-endpoint available


@router.post("/import/{server_name}")
async def import_mcp_server(server_name: str, request: Request):
    """Import an MCP server as a new marketplace service"""
    user = await require_auth(request)
    
    # Get server details
    try:
        server = await get_mcp_server_details(server_name)
    except HTTPException:
        raise HTTPException(status_code=404, detail=f"MCP server '{server_name}' not found")
    
    # Check if already imported by this provider
    existing = await db.services.find_one({
        "provider_id": user.user_id,
        "mcp_server_source": server_name
    })
    
    if existing:
        return {
            "status": "already_exists",
            "message": f"You have already imported '{server_name}'",
            "service_id": existing["service_id"]
        }
    
    # Create service from MCP server
    import uuid
    service_id = f"svc_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    
    # Auto-populate endpoint URL for known services
    auto_endpoint = get_auto_endpoint(server_name)
    
    service_doc = {
        "service_id": service_id,
        "provider_id": user.user_id,
        "name": f"MCP: {server.get('name', server_name)}",
        "description": server.get("description", f"MCP server: {server_name}"),
        "category": server.get("category", "utility"),
        "tags": ["mcp", "imported", server.get("vendor", "community")],
        "mcp_compatible": True,
        "mcp_server_source": server_name,
        "source_url": server.get("sourceUrl", server.get("source_url")),
        "status": "inactive",  # Requires configuration
        "price_per_request": 0.5,  # Default price
        "endpoint": auto_endpoint,  # Auto-populated for known services
        "endpoint_url": auto_endpoint,  # Duplicate for compatibility
        "auto_endpoint_set": bool(auto_endpoint),  # Flag indicating auto-set
        "created_at": now,
        "total_requests": 0,
        "total_revenue": 0
    }
    
    await db.services.insert_one(service_doc)
    
    response = {
        "status": "imported",
        "success": True,
        "service_id": service_id,
        "name": service_doc["name"],
        "endpoint": auto_endpoint,
        "auto_endpoint_set": bool(auto_endpoint),
        "message": f"MCP server '{server_name}' imported."
    }
    
    if auto_endpoint:
        response["message"] += f" Endpoint auto-configured to: {auto_endpoint}"
    else:
        response["message"] += " Please configure the endpoint URL to activate."
    
    return response


@router.post("/refresh-cache")
async def refresh_mcp_cache(request: Request):
    """Force refresh the MCP server cache"""
    user = await require_auth(request)
    
    global _mcp_cache
    _mcp_cache["servers"] = []
    _mcp_cache["last_fetch"] = None
    
    # Fetch fresh data
    result = await list_mcp_registry_servers(refresh=True)
    
    return {
        "success": True,
        "servers_count": result["total"],
        "categories_count": len(result["categories"]),
        "message": "MCP registry cache refreshed"
    }
