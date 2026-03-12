# NEXUS — Agent-as-a-Service (AaaS) on Cardano

## Original Problem Statement
Build a marketplace where businesses can offer APIs, data services, and AI tools for autonomous AI agents to discover, pay for, and use on demand. The platform must be strictly non-custodial -- it verifies on-chain payment proofs but never holds user funds.

## Brand Positioning
**NEXUS AaaS** — The First Non-Custodial Agent-as-a-Service Platform + Skills Registry on Cardano.

## Core Architecture
- **Frontend**: React (port 3000)
- **Backend**: FastAPI (port 8001)
- **Database**: MongoDB
- **Authentication**: Emergent-managed Google social login
- **AI**: Multi-provider LLM via Emergent LLM Key (GPT-5.2)
- **Payments**: Masumi Protocol (Cardano blockchain, non-custodial escrow) -- **MAINNET LIVE**

## Protocol Stack (7 Protocols)

| Protocol | Purpose | Status |
|----------|---------|--------|
| AgentSkills (SKILL.md) | Skill discovery & progressive disclosure | LIVE |
| A2A | Agent-to-Agent invocation | LIVE |
| MCP | Tool execution | LIVE |
| UCP | Agent-driven commerce | LIVE |
| ANP | Network federation | LIVE |
| Masumi | Non-custodial Cardano payments | LIVE (Mainnet) |
| AITP | Service invocation | LIVE |

## Key API Endpoints

### Skill Hosting as a Service
- `POST /api/skills/register` - Register a third-party skill on the registry
- `GET /api/skills/hosted` - List all hosted skills (filter by status, tag, price)
- `GET /api/skills/hosted/{id}` - Get hosted skill metadata (JSON)
- `GET /api/skills/hosted/{id}/raw` - Get hosted skill SKILL.md (markdown)
- `PUT /api/skills/hosted/{id}` - Update a hosted skill (api_key auth)
- `DELETE /api/skills/hosted/{id}` - Remove a hosted skill (api_key auth)
- `POST /api/skills/hosted/{id}/verify` - Admin: approve/reject a skill
- `GET /api/skills/stats` - Registry statistics

### SKILL.md Registry
- `GET /api/well-known/skill.md` - Master SKILL.md for entire platform
- `GET /api/skills` - Unified registry (NEXUS + hosted skills)
- `GET /api/skills/search` - Unified search (supports source=nexus|hosted filter)
- `GET /api/skills/{slug}` - Individual NEXUS skill metadata (JSON)
- `GET /api/skills/{slug}/raw` - Raw NEXUS SKILL.md (markdown)

### High-Value Agent Services
- `POST /api/original-services/orchestrator` - Chain services into workflows ($1.00)
- `POST /api/original-services/trust-score` - On-chain trust scores ($0.75)

### Admin Migration Endpoints
- `POST /api/admin/fix-urls` - Fix stale service URLs to use PUBLIC_URL
- `POST /api/admin/fix-ownership` - Fix service ownership (auto-detects admin or pass ?email=)

### A2A / UCP / Discovery / Masumi / Revenue
- `GET /.well-known/agent.json`, `/api/a2a/agent-cards`, `POST /api/a2a/invoke/{slug}`
- `GET /api/ucp/catalog`, `POST /api/ucp/checkout`
- `GET /api/discover` - Filterable discovery
- `POST /api/masumi/create-payment` - Create escrow payment
- `GET /api/revenue/dashboard` - Revenue metrics (admin only)

## Completed Features

### Done
- [x] 30 native AI services with LLM execution
- [x] Orchestrator Agent — chains services into workflows
- [x] Trust/Reputation Agent — on-chain trust scores
- [x] SKILL.md Registry — master skill, per-service skills, search
- [x] Skill Hosting as a Service — third-party providers register skills on NEXUS registry
- [x] Unified search merges NEXUS + hosted skills
- [x] Masumi payment integration (mainnet live)
- [x] A2A, UCP, MCP, ANP, AITP protocol integrations
- [x] Admin RBAC on wallet/revenue endpoints
- [x] AaaS rebranding
- [x] P0 Fix: My Services page + ANP Health Check restored (fix-ownership migration) — Feb 2026
- [x] Agentverse router expanded: all 30 services wired with keyword detection — Mar 2026
- [x] LLM Gateway service: 5-model multi-provider AI gateway with smart routing, tiered pricing, auto-fallback — Mar 2026
- [x] ClawHub skill bundles: 31 services packaged as OpenClaw-compatible SKILL.md bundles — Mar 2026

### P1 - Next
- [ ] Publish skills to ClawHub (requires: npm install clawhub-cli + clawhub login + ./publish_to_clawhub.sh)
- [ ] Build ElizaOS plugin for NEXUS services
- [ ] Publish/announce SKILL.md to OpenClaw/ClawHub
- [ ] Complete Agentverse Hosted Agent (user action)
- [ ] Seed LLM Gateway service in production DB after deploy

### P2 - Future
- [ ] UCP Profile Generator AI Service
- [ ] SingularityNET / Autonolas integration
- [ ] AG-UI Protocol streaming
- [ ] Service Reviews & Ratings
- [ ] Go-to-market strategy for real user adoption
