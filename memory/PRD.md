# NEXUS - AI Agent Marketplace

## Original Problem Statement
Build a marketplace where businesses can offer APIs, data services, and AI tools for autonomous AI agents to discover, pay for, and use on demand. The platform must be strictly non-custodial -- it verifies on-chain payment proofs but never holds user funds.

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
- **Verify**: https://cardanoscan.io/transaction/e84d5258ddfa2295fa742e656805dfaf40a9dd782d77d0aa6064ff3bdf705143
- **Smart Contract**: `addr1wx7j4kmg2cs7yf92uat3ed4a3u97kr7axxr4avaz0lhwdsq87ujx7`
- **Selling Wallet**: `addr1qx9an958ggledheyjkqctjh99tzxx7an06tuccx883lwanwquwzf3z3al2sap22qszlg9rcn2wlvdawe5rrcje5ej0ls0resat`
- **Balance**: ~37.75 ADA

### Mainnet Config
- `MASUMI_NETWORK=Mainnet` in backend/.env
- `BLOCKFROST_API_KEY_MAINNET` set on Railway
- Monitoring service running on Railway

## Full Agent Flow (Production)
```
1. Agent discovers services -> GET /api/mcp/tools (29 services)
2. Agent creates payment -> POST /api/masumi/create-payment
3. Buyer locks funds in escrow -> POST /purchase/ (Masumi API)
4. Agent calls service -> POST /api/original-services/{service}
   with X-Payment-Proof: {masumi_payment_id}
5. Service verifies on-chain FundsLocked -> executes AI service
6. Auto-completion middleware submits result hash -> escrow releases
```

## Key API Endpoints

### Service Discovery
- `GET /api/mcp/tools` - Discover all 29 services
- `GET /api/health` - Health check

### Masumi Payment
- `GET /api/masumi/status` - System status (shows Mainnet)
- `GET /api/masumi/wallets` - Wallet addresses
- `POST /api/masumi/register-agent` - Register on Cardano
- `GET /api/masumi/registry-status` - Check registration
- `POST /api/masumi/create-payment` - Create escrow payment
- `GET /api/masumi/payment/{id}` - Check payment status

### Revenue Dashboard
- `GET /api/revenue/dashboard` - Main revenue metrics (Mainnet)
- `GET /api/revenue/payments` - Payment history from Masumi
- `GET /api/revenue/services` - Per-service revenue breakdown

### AI Services (require X-Payment-Proof header)
- 29+ services under /api/original-services/

## Prioritized Backlog

### P0 - Done
- [x] 29 AI services with LLM execution
- [x] Masumi payment integration (testnet verified E2E)
- [x] Payment-to-service-execution wired
- [x] Mainnet deployment - agent registered on Cardano mainnet
- [x] Auto-completion middleware for escrow release
- [x] Replay protection
- [x] Revenue Dashboard - route /revenue, nav links, backend APIs
- [x] x402 payment logic fully removed - replaced with Masumi references

### P1 - Next
- [ ] Deploy to production (user needs to click deploy)
- [ ] Complete Agentverse Hosted Agent (user action required)
- [ ] Clean up dead x402 page files from disk (X402EcosystemPage.jsx, X402PaymentsPage.jsx, X402AdminPage.jsx)

### P2 - Future
- [ ] SingularityNET / Autonolas integration
- [ ] AG-UI Protocol streaming
- [ ] Service Reviews & Ratings

## Technical Notes
- Masumi service on Railway: `https://masumi-payment-service-production-4e8d.up.railway.app`
- Blockfrost mainnet key: `mainnetCa17...` (on Railway)
- SEED_ONLY_IF_EMPTY set to false (allows re-seeding)
- Mainnet smart contracts are still in audit (low risk for sellers, small amounts)
- Registration used ~0.25 ADA in fees
- x402 dead files still on disk but NOT imported/routed (safe to delete)
