# NEXUS - AI Agent Marketplace

## Original Problem Statement
Build a marketplace where businesses can offer APIs, data services, and AI tools for autonomous AI agents to discover, pay for, and use on demand. The platform must be strictly non-custodial — it verifies on-chain payment proofs but never holds user funds. The platform creates and sells its own original, AI-powered services using the Emergent LLM Key.

## Core Architecture
- **Frontend**: React (port 3000)
- **Backend**: FastAPI (port 8001)
- **Database**: MongoDB
- **Authentication**: Emergent-managed Google social login
- **AI**: Multi-provider LLM via Emergent LLM Key (GPT-5.2)
- **Payments**: Masumi Protocol (Cardano blockchain, non-custodial escrow)

## What's Been Implemented

### Completed (Feb 2026)
- 29+ proprietary AI services (research, code review, translation, sentiment, etc.)
- Multi-protocol support: ACP, A2A, ANP, AITP, MCP
- 11 marketplace agents (discovery, curation, analytics, etc.)
- Emergent Google Auth integration
- IPFS integration via Pinata
- AP2 (Google) protocol integration
- Agentverse integration (adapter endpoint + hosted agent script)
- Production deployment with DB migration workflow

### Masumi Payment Protocol - FULLY INTEGRATED & TESTED (Feb 27, 2026)

**On-chain registration:**
- Agent registered on Cardano Preprod blockchain
- Agent ID: `7e8bdaf2b2b919a3a4b94002cafb50086c0c845fe535d07a77ab7f77...`
- Registration TX: `d7db924c64f247fc7ed19afff1ee6d5652cc154fbe5a28f25dfe90eaa02f298a` (Block 4459788)

**Full E2E payment flow verified on Cardano Preprod:**
1. Seller creates payment → escrow smart contract created
2. Buyer locks 2 ADA → TX `eb3a4085...` (Block 4459838, 6+ confirmations)
3. Seller submits result → TX `890072a3...` (Block 4459875, Confirmed)

**Payment-to-Service-Execution WIRED (Feb 27, 2026):**
- Created unified payment verification module (`payment_verification.py`)
- Supports x402 (legacy), Masumi (Cardano), and sandbox payment proofs
- All 29 services accept Masumi payment IDs as `X-Payment-Proof` header
- Auto-completion middleware: after service execution, automatically submits result hash to release Masumi escrow
- Replay protection: each payment can only be used once
- 402 Payment Required responses include both x402 and Masumi payment instructions
- Testing: 16/16 tests passed (100% backend + frontend)

## Full Agent Flow (Production Ready)
```
1. Agent discovers services → GET /api/mcp/tools (29 services)
2. Agent creates payment → POST /api/masumi/create-payment
3. Buyer locks funds in escrow → POST /purchase/ (Masumi API)
4. Agent calls service → POST /api/original-services/{service} 
   with X-Payment-Proof: {masumi_payment_id}
5. Service verifies on-chain FundsLocked → executes AI service
6. Auto-completion middleware submits result hash → escrow releases
```

## Key API Endpoints

### Service Discovery
- `GET /api/mcp/tools` - Discover all 29 services
- `GET /api/health` - Health check

### Masumi Payment
- `GET /api/masumi/status` - System status
- `GET /api/masumi/wallets` - Wallet addresses
- `POST /api/masumi/register-agent` - Register on Cardano
- `GET /api/masumi/registry-status` - Check registration
- `POST /api/masumi/create-payment` - Create escrow payment
- `GET /api/masumi/payment/{id}` - Check payment status
- `POST /api/masumi/complete-payment` - Release escrow

### AI Services (all require X-Payment-Proof header)
- `POST /api/original-services/research` - AI Research Assistant
- `POST /api/original-services/code-review` - Code Review
- `POST /api/original-services/translate` - Translation
- `POST /api/original-services/sentiment-analysis` - Sentiment Analysis
- `POST /api/original-services/summarize` - Text Summarizer
- ... and 24 more services

## Prioritized Backlog

### P0 - Done
- [x] Masumi payment integration (on-chain, testnet)
- [x] Agent registration on Cardano blockchain
- [x] Full E2E buyer→escrow→seller flow tested
- [x] Payment-to-service-execution wired (unified verification)
- [x] Auto-completion middleware for escrow release
- [x] Replay protection

### P1 - Next (Mainnet Readiness)
- [ ] Switch to Cardano Mainnet (config + Blockfrost key + re-register)
- [ ] Fund mainnet selling wallet with real ADA
- [ ] Remove/deprecate old x402 payment logic
- [ ] Complete Agentverse Hosted Agent (user action needed)

### P2 - Future
- [ ] Provider Analytics Dashboard
- [ ] Explore SingularityNET / Autonolas marketplaces
- [ ] AG-UI Protocol for real-time streaming
- [ ] Service Reviews & Ratings
- [ ] Multi-chain support expansion
- [ ] Agent reputation scoring via paid tx history

## Technical Notes
- Masumi service is self-hosted on Railway by user
- Selling wallet: `addr_test1qpp6s4dj8ydjxs73qkkrwl6n2t3fd3kuz0r8tdzcsfwp5mk6xzaqmzjmxxcs00vnhlyd6qygle74z3unkt6c8t4k5k2qf63pnd`
- Purchasing wallet: `addr_test1qqlfh3j3sv2tjkucuduzy9r30ad830ue77jde5z35889296rslcwe392vnn2rd2uncsanpsurvm62zg387f490dpv3jsjswen3`
- User's funded wallet (Eternl): `addr_test1qz4gwl500xdvwscap840r3ly9tyfklxsytdwygjja6d3d5j0kwae7h0yxymtq2sv9zmsyjjpt25u3j960qu5lsak7jzqhdp5eq` (10,000 test ADA)
- Production vs Preview are separate environments requiring re-deploy
- Masumi monitoring service must be running for transaction processing
- Masumi registry: Fixed pricing with `Pricing` array, `unit: ""` for ADA
- `identifierFromPurchaser` must be hex string, max 26 chars
- `payByTime` must be before `submitResultTime` with 5min+ gap
- For Fixed pricing agents, `RequestedFunds` must be null
