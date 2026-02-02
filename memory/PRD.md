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

## What's Been Implemented (Phase 1 MVP)
**Date: Feb 2, 2026**

### Backend (FastAPI + MongoDB)
- User authentication with wallet address
- JWT token-based session management
- Listings API (CRUD, search, filters, categories)
- Orders API with escrow simulation
- Disputes API with admin resolution
- User profiles with reputation

### Frontend (React + TailwindCSS + shadcn/ui)
- Modern dark Web3 theme (Unbounded + Manrope fonts)
- Homepage with hero, features, categories
- Marketplace with search/filter/sort
- Listing detail with purchase flow
- Create listing form
- My Orders (purchases + sales)
- Order detail with status timeline
- Dispute management
- Admin dashboard
- User profile

### Key Features
- Generate test wallet for demo
- Mock escrow creation/release
- Order workflow automation
- Real-time status updates

## MOCKED APIs
- **XRPL Transactions**: Escrow create/release simulated on backend
- **Shipping Tracking**: Mock tracking numbers

## Prioritized Backlog

### P0 - Critical (Next Phase)
- [ ] Real XRPL testnet integration with xrpl-py
- [ ] XUMM wallet connection
- [ ] Real escrow transactions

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

## Tech Stack
- **Frontend**: React 19, TailwindCSS, shadcn/ui, Framer Motion
- **Backend**: FastAPI, Motor (async MongoDB), PyJWT
- **Database**: MongoDB
- **Blockchain**: XRPL (currently mocked)

## Next Tasks
1. Integrate real XRPL testnet transactions
2. Add XUMM wallet SDK
3. Implement image upload
4. Add email notifications for order updates
