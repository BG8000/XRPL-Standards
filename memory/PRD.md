# NEXUS — Agent-as-a-Service (AaaS) on Cardano

## Original Problem Statement
Build a marketplace where businesses can offer APIs, data services, and AI tools for autonomous AI agents to discover, pay for, and use on demand. The platform must be strictly non-custodial -- it verifies on-chain payment proofs but never holds user funds.

## Brand Positioning
**NEXUS AaaS** — The First Non-Custodial Agent-as-a-Service Platform on Cardano. 30 AI services, 7 protocols, zero custody.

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

## Full Agent Flow (Production)
```
1. Agent reads /.well-known/skill.md OR /.well-known/agent.json → discovers 30 skills
2. Agent queries /api/skills/search?q=translate → finds matching skills
3. Agent reads /api/skills/{slug}/raw → gets full SKILL.md with schema + payment info
4. Agent creates payment → POST /api/masumi/create-payment
5. Agent invokes via A2A → POST /api/a2a/invoke/{slug} with X-Payment-Proof header
6. Service executes AI → escrow releases to selling wallet
```

## Protocol Stack (7 Protocols)

| Protocol | Purpose | Status |
|----------|---------|--------|
| **AgentSkills (SKILL.md)** | Skill discovery & progressive disclosure | LIVE |
| **A2A** | Agent-to-Agent invocation | LIVE |
| **MCP** | Tool execution | LIVE |
| **UCP** | Agent-driven commerce | LIVE |
| **ANP** | Network federation | LIVE |
| **Masumi** | Non-custodial Cardano payments | LIVE (Mainnet) |
| **AITP** | Service invocation | LIVE |

## Key API Endpoints

### SKILL.md Registry (NEW)
- `GET /api/well-known/skill.md` - Master SKILL.md for entire platform
- `GET /api/skills` - Skills registry (list all 30 skills with URLs)
- `GET /api/skills/search?q=...` - Semantic skill search
- `GET /api/skills/{slug}` - Individual skill metadata (JSON)
- `GET /api/skills/{slug}/raw` - Raw SKILL.md (markdown, agent-consumable)

### High-Value Agent Services (NEW)
- `POST /api/original-services/orchestrator` - Chain services into workflows ($1.00)
- `POST /api/original-services/trust-score` - On-chain trust scores ($0.75)
- `GET /api/original-services/orchestrator/info` - Orchestrator details
- `GET /api/original-services/trust-score/info` - Trust agent details

### A2A Discovery
- `GET /.well-known/agent.json` - A2A Agent Card (RFC 8615)
- `GET /api/a2a/agent-cards` - All 30 services
- `POST /api/a2a/invoke/{slug}` - Execute service via A2A

### UCP / Discovery / Masumi / Revenue
- `GET /api/ucp/catalog` - UCP catalog (30 services)
- `GET /api/discover` - Filterable discovery for agents
- `POST /api/masumi/create-payment` - Create escrow payment
- `GET /api/revenue/dashboard` - Revenue metrics (admin only)

## Completed Features

### Done
- [x] 30 AI services with LLM execution
- [x] **Orchestrator Agent** — Chains multiple services into automated workflows with LLM planning
- [x] **Trust/Reputation Agent** — On-chain trust scores from Masumi/Cardano transaction data
- [x] **SKILL.md Registry** — Master skill, per-service skills, search, registry (AgentSkills standard)
- [x] Masumi payment integration (mainnet live)
- [x] A2A, UCP, MCP, ANP, AITP protocol integrations
- [x] Machine-first `/api/discover` endpoint with filtering
- [x] Admin RBAC on wallet/revenue endpoints
- [x] AaaS rebranding across frontend and backend

### P1 - Next
- [ ] Build ElizaOS plugin for NEXUS services
- [ ] Publish/announce SKILL.md to OpenClaw/ClawHub registry
- [ ] Complete Agentverse Hosted Agent (user action)

### P2 - Future
- [ ] UCP Profile Generator AI Service
- [ ] SingularityNET / Autonolas integration
- [ ] AG-UI Protocol streaming
- [ ] Service Reviews & Ratings
