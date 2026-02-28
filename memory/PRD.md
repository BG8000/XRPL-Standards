# NEXUS — Agent-as-a-Service (AaaS) on Cardano

## Original Problem Statement
Build a marketplace where businesses can offer APIs, data services, and AI tools for autonomous AI agents to discover, pay for, and use on demand. The platform must be strictly non-custodial -- it verifies on-chain payment proofs but never holds user funds.

## Brand Positioning
**NEXUS AaaS** — The First Non-Custodial Agent-as-a-Service Platform on Cardano. 30 AI services, 6 protocols, zero custody.

## Core Architecture
- **Frontend**: React (port 3000)
- **Backend**: FastAPI (port 8001)
- **Database**: MongoDB
- **Authentication**: Emergent-managed Google social login
- **AI**: Multi-provider LLM via Emergent LLM Key (GPT-5.2)
- **Payments**: Masumi Protocol (Cardano blockchain, non-custodial escrow) -- **MAINNET LIVE**

## MAINNET DEPLOYMENT (Feb 27, 2026)

### On-Chain Registration
- **Network**: Cardano Mainnet
- **Agent ID**: `ad6424e3ce9e47bbd8364984bd731b41de591f1d11f6d7d43d0da9b93cde9366...`
- **Registration TX**: `e84d5258ddfa2295fa742e656805dfaf40a9dd782d77d0aa6064ff3bdf705143`
- **Selling Wallet**: `addr1qx9an958ggledheyjkqctjh99tzxx7an06tuccx883lwanwquwzf3z3al2sap22qszlg9rcn2wlvdawe5rrcje5ej0ls0resat`
- **Balance**: ~37.75 ADA

## Full Agent Flow (Production)
```
1. Agent fetches /.well-known/agent.json -> discovers 30 skills with invoke URLs
2. Agent reads agent card -> GET /api/a2a/agent-card/{slug}
3. Agent creates payment -> POST /api/masumi/create-payment
4. Buyer locks funds in escrow -> POST /purchase/ (Masumi API)
5. Agent invokes via A2A -> POST /api/a2a/invoke/{slug} with X-Payment-Proof header
6. Service executes AI -> escrow releases to selling wallet
```

## Key API Endpoints

### A2A Discovery (Standard)
- `GET /.well-known/agent.json` - **A2A Agent Card** (RFC 8615 standard)
- `GET /api/a2a/agent-cards` - Discover all 30 services with A2A URLs
- `GET /api/a2a/agent-card/{slug}` - Full agent card per service
- `POST /api/a2a/invoke/{slug}` - Execute service via A2A protocol

### High-Value Agent Services
- `POST /api/original-services/orchestrator` - Chain multiple services into workflows ($1.00)
- `GET /api/original-services/orchestrator/info` - Orchestrator service info
- `POST /api/original-services/trust-score` - On-chain trust scores ($0.75)
- `GET /api/original-services/trust-score/info` - Trust agent service info

### UCP - Universal Commerce Protocol
- `GET /api/ucp/profile` - UCP Merchant Profile
- `GET /api/ucp/catalog` - Full catalog in UCP format
- `POST /api/ucp/checkout` - Create checkout session

### Machine-First Discovery
- `GET /api/discover` - Query services by capability, price, input type
- `GET /api/discover/tags` - List all filterable capability tags

### Masumi Payment
- `POST /api/masumi/create-payment` - Create escrow payment
- `GET /api/masumi/payment/{id}` - Check payment status
- `GET /api/masumi/wallets` - Wallet addresses (admin only)

### Revenue Dashboard
- `GET /api/revenue/dashboard` - Main revenue metrics (admin only)
- `GET /api/revenue/payments` - Payment history
- `GET /api/revenue/services` - Per-service revenue

## Completed Features

### Done
- [x] 30 AI services with LLM execution (28 original + 2 high-value agents)
- [x] **Orchestrator Agent** - Chains multiple services into automated workflows with LLM planning
- [x] **Trust/Reputation Agent** - On-chain trust scores from Masumi/Cardano transaction data
- [x] Masumi payment integration (mainnet live)
- [x] Auto-completion middleware for escrow release
- [x] Revenue Dashboard (route /revenue, nav links, backend APIs)
- [x] x402 payment logic fully removed -- replaced with Masumi
- [x] A2A endpoint URLs for all services (agent-card, invoke, seed)
- [x] UCP integration (merchant profile, catalog, checkout flow, per-service toggle in UI)
- [x] Machine-first `/api/discover` endpoint with filtering
- [x] Admin RBAC on wallet/revenue endpoints
- [x] AaaS rebranding across frontend and backend

### P1 - Next
- [ ] Build ElizaOS plugin for NEXUS services
- [ ] Publish SKILL.md files to OpenClaw/ClawHub registry
- [ ] Complete Agentverse Hosted Agent (user action)

### P2 - Future
- [ ] UCP Profile Generator AI Service
- [ ] SingularityNET / Autonolas integration
- [ ] AG-UI Protocol streaming
- [ ] Service Reviews & Ratings
