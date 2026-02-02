# XRPL Decentralized Marketplace - PRD

## Project Overview
A full-stack decentralized marketplace web application for buying and selling physical goods using XRP Ledger (XRPL) for payments. The platform provides Web2-like user experience with blockchain-powered escrow protection.

## Original Problem Statement
Build a decentralized marketplace with:
- Four user roles: buyers, sellers, arbitrators (future), admins
- Fixed-price listings with images, descriptions, pricing
- XRPL escrow transactions for secure payments
- Wallet integration (external + embedded)
- Order tracking with status workflow
- Admin-reviewed dispute resolution
- Reputation system

## User Personas
1. **Buyers** - Browse, purchase items with escrow protection
2. **Sellers** - List items, manage sales, ship orders
3. **Admins** - Review disputes, moderate platform

## Core Requirements (Static)
- [x] Wallet-based authentication (JWT)
- [x] Listing CRUD with images
- [x] Category-based browsing
- [x] Search and filter functionality
- [x] Fixed-price purchases
- [x] Escrow creation on purchase
- [x] Order status tracking (Pending → Paid → Shipped → Delivered → Completed)
- [x] Dispute creation and admin resolution
- [x] User reputation tracking

## What's Been Implemented

### Phase 1 MVP - Feb 2, 2026
- User authentication with wallet address
- JWT token-based session management
- Listings API (CRUD, search, filters, categories)
- Orders API with escrow simulation
- Disputes API with admin resolution
- User profiles with reputation
- Modern dark Web3 theme UI

### Phase 1.5 - XRPL Testnet Integration - Feb 2, 2026
- **Real XRPL Wallet Generation** via testnet faucet (1000 XRP funded)
- **Real Balance Fetching** from XRPL ledger
- **Transaction History** from real blockchain
- **XRPL Explorer Links** to testnet.xrpl.org
- **Escrow Creation** on real XRPL testnet
- **Profile Page** shows live on-chain data

### Phase 2 - Image Upload - Feb 2, 2026
- **Drag & Drop Image Upload** for product listings
- **Multiple Image Support** (up to 5 per listing)
- **File Type Validation** (JPG, PNG, GIF, WebP)
- **File Size Limits** (5MB per image)
- **Upload/URL Toggle** - supports both direct upload and URL paste
- **Image Preview Grid** with remove functionality
- **Static File Serving** via /api/uploads/

### Backend (FastAPI + MongoDB + XRPL)
- xrpl_service.py - Real XRPL testnet integration
- Wallet generation with faucet funding
- Balance queries from ledger
- Escrow create/finish/cancel transactions
- Transaction history retrieval

### Frontend (React + TailwindCSS + shadcn/ui)
- WalletModal with real XRPL wallet generation
- Profile page with live balance & transactions
- Explorer links for all blockchain data
- Escrow status with on-chain verification

## Tech Stack
- **Frontend**: React 19, TailwindCSS, shadcn/ui, Framer Motion
- **Backend**: FastAPI, Motor (async MongoDB), PyJWT, xrpl-py
- **Database**: MongoDB
- **Blockchain**: XRPL Testnet (REAL integration)

## XRPL Integration Status
- ✅ Wallet Generation (testnet faucet)
- ✅ Balance Fetching (real ledger)
- ✅ Transaction History (on-chain)
- ✅ Escrow Creation (real transactions)
- ✅ Explorer Links (testnet.xrpl.org)
- ✅ XUMM Wallet Integration (UI ready, needs API keys)

## XUMM Setup Instructions
To enable XUMM wallet sign-in:
1. Go to https://apps.xumm.dev and create an account
2. Create a new application to get API credentials
3. Add to backend/.env:
   ```
   XUMM_API_KEY=your_api_key
   XUMM_API_SECRET=your_api_secret
   ```
4. Restart backend: `sudo supervisorctl restart backend`

## Prioritized Backlog

### P0 - Critical (Next Phase)
- [ ] XUMM wallet SDK integration
- [ ] Escrow release flow with real XRPL finish

### P1 - High Priority
- [ ] Auction listings (bidding system)
- [ ] Seller bond requirement
- [ ] Shipping carrier API integration
- [ ] Image upload (S3/Cloudinary)

### P2 - Medium Priority
- [ ] Decentralized juror arbitration
- [ ] On-chain reputation badges
- [ ] Featured listings (paid)
- [ ] Platform fee collection

### P3 - Nice to Have
- [ ] Email notifications
- [ ] Push notifications
- [ ] Mobile app
- [ ] Multi-currency support

## Next Tasks
1. Add XUMM wallet SDK for mobile signing
2. Implement escrow release with on-chain verification
3. Add image upload functionality
4. Add email notifications for order updates
