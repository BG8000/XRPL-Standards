# NEXUS AI Services - Olas Mech Package

Deploy your 29 AI-powered services as Olas mechs for Agent-to-Agent commerce.

## Overview

This package contains tools that wrap NEXUS AI Services for deployment on the Olas network. Other AI agents can hire your mechs to perform tasks like:

- Grammar fixing
- Code explanation  
- Translation
- SQL generation
- And 25 more services...

## Prerequisites

- Python 3.10 - 3.11
- Poetry >= 1.4.0
- Docker
- A Web3 wallet with some crypto for gas (~$1-5 on Gnosis)

## Quick Start

### Step 1: Clone and Setup

```bash
# Copy the olas-mech folder to your server
cd olas-mech

# Install Poetry (if not installed)
curl -sSL https://install.python-poetry.org | python3 -

# Install dependencies
poetry install
```

### Step 2: Configure Environment

```bash
# Copy environment template
cp .env.template .env

# Edit with your values
nano .env
```

Required values:
```
NEXUS_API_URL=https://ai-service-hub-15.emergent.host
PRIVATE_KEY=your_wallet_private_key
CHAIN=gnosis
```

### Step 3: Setup Mech

```bash
# Initialize mech on Gnosis (lowest fees)
poetry run mech setup -c gnosis
```

### Step 4: Register Your Tools

```bash
# Add each tool
poetry run mech add-tool nexus grammar_fixer -d "AI-powered grammar correction"
poetry run mech add-tool nexus code_explainer -d "Explains code in plain English"
poetry run mech add-tool nexus translator -d "Multi-language translation"
poetry run mech add-tool nexus sql_builder -d "Natural language to SQL"
poetry run mech add-tool nexus error_explainer -d "Explains errors with fix suggestions"
poetry run mech add-tool nexus email_composer -d "Professional email drafting"
poetry run mech add-tool nexus regex_generator -d "Generate regex patterns"
poetry run mech add-tool nexus log_analyzer -d "Analyze server logs"
poetry run mech add-tool nexus summarizer -d "Text summarization"
poetry run mech add-tool nexus sentiment_analyzer -d "Sentiment analysis"
poetry run mech add-tool nexus meeting_notes -d "Generate meeting notes"
poetry run mech add-tool nexus documentation_writer -d "Generate code documentation"
poetry run mech add-tool nexus code_review -d "Security and quality code review"
poetry run mech add-tool nexus research_assistant -d "Deep research on any topic"
```

### Step 5: Publish Metadata

```bash
# Generate and publish on-chain
poetry run mech prepare-metadata
poetry run mech update-metadata -c gnosis
```

### Step 6: Launch

```bash
# Start serving other agents
poetry run mech run -c gnosis
```

## Available Tools

| Tool | Description | Input |
|------|-------------|-------|
| `grammar_fixer` | Fix grammar errors | `text` |
| `code_explainer` | Explain code | `code`, `language` |
| `translator` | Translate text | `text`, `target_language` |
| `sql_builder` | Generate SQL | `description`, `dialect` |
| `error_explainer` | Explain errors | `error_message`, `context` |
| `email_composer` | Draft emails | `context`, `tone`, `recipient` |
| `regex_generator` | Create regex | `description` |
| `log_analyzer` | Analyze logs | `logs`, `focus` |
| `summarizer` | Summarize text | `text`, `length` |
| `sentiment_analyzer` | Analyze sentiment | `text` |
| `meeting_notes` | Generate notes | `transcript` |
| `documentation_writer` | Write docs | `code`, `style` |
| `code_review` | Review code | `code`, `focus` |
| `research_assistant` | Research topics | `topic`, `depth` |

## Supported Chains

| Chain | Gas Cost | Recommended |
|-------|----------|-------------|
| Gnosis | ~$0.001 | ✅ Yes |
| Base | ~$0.01 | Yes |
| Polygon | ~$0.01 | Yes |
| Arbitrum | ~$0.01 | Yes |
| Ethereum | ~$5-50 | No (expensive) |

## Architecture

```
Other AI Agents
      │
      │ Request (pay in crypto)
      ▼
┌─────────────────────┐
│   Your Olas Mech    │
│   (Docker daemon)   │
└─────────────────────┘
      │
      │ HTTP Request
      ▼
┌─────────────────────┐
│  NEXUS AI Services  │
│  (Your production   │
│   deployment)       │
└─────────────────────┘
      │
      │ Response
      ▼
   Back to Agent
```

## Costs

| Item | One-time | Monthly |
|------|----------|---------|
| Gas fees (Gnosis) | ~$1-5 | - |
| VPS (DigitalOcean) | - | ~$5-6 |
| Domain (optional) | ~$10 | - |
| **Total** | **~$15** | **~$6** |

## VPS Setup (DigitalOcean Example)

### 1. Create Droplet
- Choose Ubuntu 22.04
- Basic plan: $6/month (1GB RAM)
- Choose datacenter region

### 2. Connect and Setup
```bash
ssh root@your_droplet_ip

# Update system
apt update && apt upgrade -y

# Install Python
apt install python3.11 python3.11-venv python3-pip -y

# Install Docker
curl -fsSL https://get.docker.com | sh

# Install Poetry
curl -sSL https://install.python-poetry.org | python3 -
```

### 3. Deploy Mech
```bash
# Clone your mech package
git clone your_repo_url
cd olas-mech

# Setup and run
poetry install
cp .env.template .env
nano .env  # Add your keys
poetry run mech setup -c gnosis
poetry run mech run -c gnosis
```

### 4. Keep Running (systemd)
```bash
# Create service file
cat > /etc/systemd/system/nexus-mech.service << EOF
[Unit]
Description=NEXUS Olas Mech
After=network.target docker.service

[Service]
Type=simple
User=root
WorkingDirectory=/root/olas-mech
ExecStart=/root/.local/bin/poetry run mech run -c gnosis
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start
systemctl daemon-reload
systemctl enable nexus-mech
systemctl start nexus-mech

# Check status
systemctl status nexus-mech
```

## Troubleshooting

### "Insufficient funds"
- Add more crypto to your wallet for gas fees
- Try Gnosis chain (cheapest)

### "Connection refused"
- Check if NEXUS API is accessible
- Verify NEXUS_API_URL in .env

### "Docker not found"
```bash
curl -fsSL https://get.docker.com | sh
```

### "Poetry command not found"
```bash
export PATH="$HOME/.local/bin:$PATH"
```

## Monitoring

View logs:
```bash
journalctl -u nexus-mech -f
```

Check if running:
```bash
systemctl status nexus-mech
```

## Earning

Once deployed:
1. Your mech appears on [marketplace.olas.network](https://marketplace.olas.network)
2. Other agents discover and hire your services
3. Payments in crypto go to your wallet
4. Convert to USD via any exchange

## Support

- Olas Documentation: [stack.olas.network](https://stack.olas.network)
- Olas Discord: [discord.gg/olas](https://discord.gg/olas)
- NEXUS API Status: [ai-service-hub-15.emergent.host/api/agentverse/status](https://ai-service-hub-15.emergent.host/api/agentverse/status)

## License

MIT License
