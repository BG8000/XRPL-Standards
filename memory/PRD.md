# NEXUS - AI Agent Marketplace

## Original Problem Statement
Build a marketplace where businesses can offer APIs, data services, and AI tools for autonomous AI agents to discover, pay for, and use on demand. The platform must be strictly non-custodial — it verifies on-chain payment proofs but never holds user funds. The platform creates and sells its own original, AI-powered services using the Emergent LLM Key.

## Core Architecture
- **Frontend**: React (port 3000)
- **Backend**: FastAPI (port 8001)
- **Database**: MongoDB
- **Authentication**: Emergent-managed Google social login
- **AI**: Multi-provider LLM via Emergent LLM Key
- **Payments**: Masumi Protocol (Cardano blockchain, non-custodial escrow)

## What's Been Implemented

### Completed (Feb 2026)
- 29+ proprietary AI services (research, code, translation, etc.)
- Multi-protocol support: ACP, A2A, ANP, AITP, MCP
- 11 marketplace agents (discovery, curation, analytics, etc.)
- Emergent Google Auth integration
- IPFS integration via Pinata
- AP2 (Google) protocol integration
- Agentverse integration (adapter endpoint + hosted agent script)
- Production deployment with DB migration workflow

### Masumi Payment Protocol - FULLY TESTED E2E (Feb 26, 2026)
**On-chain registration:**
- Agent registered on Cardano Preprod blockchain
- Agent ID: `7e8bdaf2b2b919a3a4b94002cafb50086c0c845fe535d07a77ab7f77...`
- Registration TX: `d7db924c64f247fc7ed19afff1ee6d5652cc154fbe5a28f25dfe90eaa02f298a` (Block 4459788)

**Full E2E payment flow verified:**
1. Seller creates payment request → escrow created
2. Buyer locks 2 ADA in smart contract → TX `eb3a4085...` (Block 4459838, Confirmed 6+)
3. Seller submits result → TX `890072a3...` (Block 4459875, Confirmed)
4. Funds in `ResultSubmitted` state → will release to seller after unlock period

**Technical fixes applied:**
- Fixed masumi_crewai library bugs (amount format as string, missing agent_identifier)
- Rewrote payment flow with direct HTTP calls to Masumi API
- Reverse-engineered exact Masumi registry API schema from source code
- Agent identifier (from registry) required for payments, not wallet address
- identifierFromPurchaser must be hex string, max 26 chars
- payByTime must be before submitResultTime with 5min+ gap
- For Fixed pricing agents, RequestedFunds must be null

**New endpoints:**
- `GET /api/masumi/wallets` - wallet info & funding status
- `POST /api/masumi/register-agent` - on-chain agent registration
- `GET /api/masumi/registry-status` - registration status check

## Key API Endpoints
- `GET /api/masumi/status` - System status
- `GET /api/masumi/wallets` - Wallet addresses
- `POST /api/masumi/register-agent` - Register on Cardano
- `GET /api/masumi/registry-status` - Check registration
- `POST /api/masumi/create-payment` - Create escrow payment
- `GET /api/masumi/payment/{id}` - Check payment status
- `POST /api/masumi/complete-payment` - Release escrow
- `POST /api/masumi/start_job` - MIP-003 job start
- `GET /api/masumi/job_status/{id}` - MIP-003 job status

## Prioritized Backlog

### P0 - Done
- [x] Masumi payment integration (on-chain, testnet)
- [x] Agent registration on Cardano blockchain
- [x] Full E2E buyer→escrow→seller flow tested

### P1 - Next
- [ ] Build Masumi payment UI on frontend
- [ ] Remove/deprecate old x402 payment logic
- [ ] Provider Analytics Dashboard
- [ ] Complete Agentverse Hosted Agent (user action needed)

### P2 - Future
- [ ] Explore SingularityNET / Autonolas marketplaces
- [ ] AG-UI Protocol for real-time streaming
- [ ] Service Reviews & Ratings
- [ ] Multi-chain support expansion
- [ ] Agent reputation scoring via paid tx history

## Technical Notes
- Masumi service is self-hosted on Railway by user
- Selling wallet: `addr_test1qpp6s4dj8ydjxs73qkkrwl6n2t3fd3kuz0r8tdzcsfwp5mk6xzaqmzjmxxcs00vnhlyd6qygle74z3unkt6c8t4k5k2qf63pnd`
- Purchasing wallet: `addr_test1qqlfh3j3sv2tjkucuduzy9r30ad830ue77jde5z35889296rslcwe392vnn2rd2uncsanpsurvm62zg387f490dpv3jsjswen3`
- Production vs Preview are separate environments requiring re-deploy
- Masumi monitoring service must be running for transaction processing
- Eternl wallet (preprod mode) used for managing test ADA
