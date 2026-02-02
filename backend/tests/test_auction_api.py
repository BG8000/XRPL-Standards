"""
Backend API Tests for XRPL Marketplace - Auction Functionality
Tests: Auction creation, bidding, bid history, listing type filters, auth persistence
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthAndBasics:
    """Basic health check tests"""
    
    def test_api_health(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        print("✓ API health check passed")

    def test_categories_endpoint(self):
        """Test categories endpoint"""
        response = requests.get(f"{BASE_URL}/api/categories")
        assert response.status_code == 200
        categories = response.json()
        assert len(categories) > 0
        assert any(c["id"] == "electronics" for c in categories)
        print(f"✓ Categories endpoint returned {len(categories)} categories")


class TestAuthAndWallet:
    """Authentication and wallet tests"""
    
    @pytest.fixture
    def test_wallet(self):
        """Generate a test wallet"""
        response = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate")
        assert response.status_code == 200
        data = response.json()
        assert data.get("success") == True
        assert "address" in data
        print(f"✓ Generated test wallet: {data['address'][:12]}...")
        return data
    
    def test_wallet_generation(self, test_wallet):
        """Test XRPL wallet generation"""
        assert test_wallet["success"] == True
        assert len(test_wallet["address"]) > 20
        print("✓ Wallet generation successful")
    
    def test_wallet_connect(self, test_wallet):
        """Test wallet connection and auth token generation"""
        response = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": test_wallet["address"], "username": "TEST_auction_user"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["wallet_address"] == test_wallet["address"]
        print(f"✓ Wallet connected, token received")
        return data
    
    def test_auth_persistence_me_endpoint(self, test_wallet):
        """Test /auth/me endpoint for auth persistence"""
        # First connect
        connect_response = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": test_wallet["address"], "username": "TEST_auth_persist"}
        )
        assert connect_response.status_code == 200
        token = connect_response.json()["access_token"]
        
        # Now test /auth/me with the token
        me_response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert me_response.status_code == 200
        user_data = me_response.json()
        assert user_data["wallet_address"] == test_wallet["address"]
        print("✓ Auth persistence test passed - /auth/me returns correct user")


class TestAuctionCreation:
    """Auction listing creation tests"""
    
    @pytest.fixture
    def authenticated_session(self):
        """Create authenticated session with test wallet"""
        # Generate wallet
        wallet_response = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate")
        wallet_data = wallet_response.json()
        
        # Connect wallet
        connect_response = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": wallet_data["address"], "username": "TEST_auction_seller"}
        )
        auth_data = connect_response.json()
        
        session = requests.Session()
        session.headers.update({
            "Authorization": f"Bearer {auth_data['access_token']}",
            "Content-Type": "application/json"
        })
        
        return {
            "session": session,
            "wallet": wallet_data,
            "user": auth_data["user"],
            "token": auth_data["access_token"]
        }
    
    def test_create_fixed_price_listing(self, authenticated_session):
        """Test creating a fixed price listing"""
        session = authenticated_session["session"]
        
        listing_data = {
            "title": "TEST_Fixed Price Item",
            "description": "A test fixed price listing",
            "price_xrp": 50.0,
            "category": "electronics",
            "condition": "new",
            "listing_type": "fixed_price",
            "shipping_info": "Ships worldwide"
        }
        
        response = session.post(f"{BASE_URL}/api/listings", json=listing_data)
        assert response.status_code == 200
        data = response.json()
        assert data["listing_type"] == "fixed_price"
        assert data["price_xrp"] == 50.0
        assert data["title"] == "TEST_Fixed Price Item"
        print(f"✓ Fixed price listing created: {data['id'][:8]}...")
        return data
    
    def test_create_auction_listing(self, authenticated_session):
        """Test creating an auction listing with all auction fields"""
        session = authenticated_session["session"]
        
        auction_data = {
            "title": "TEST_Auction Item",
            "description": "A test auction listing",
            "price_xrp": 10.0,  # Starting price
            "category": "collectibles",
            "condition": "like_new",
            "listing_type": "auction",
            "starting_price": 10.0,
            "reserve_price": 50.0,
            "bid_increment": 2.0,
            "auction_duration_hours": 24,
            "shipping_info": "Ships to US only"
        }
        
        response = session.post(f"{BASE_URL}/api/listings", json=auction_data)
        assert response.status_code == 200
        data = response.json()
        
        # Verify auction fields
        assert data["listing_type"] == "auction"
        assert data["starting_price"] == 10.0
        assert data["reserve_price"] == 50.0
        assert data["bid_increment"] == 2.0
        assert data["auction_end_time"] is not None
        assert data["total_bids"] == 0
        assert data["current_bid"] is None
        print(f"✓ Auction listing created: {data['id'][:8]}... ends at {data['auction_end_time']}")
        return data
    
    def test_auction_requires_starting_price(self, authenticated_session):
        """Test that auction requires valid starting price"""
        session = authenticated_session["session"]
        
        # Missing starting price
        auction_data = {
            "title": "TEST_Invalid Auction",
            "description": "Should fail",
            "price_xrp": 0,
            "category": "electronics",
            "listing_type": "auction",
            "starting_price": 0,  # Invalid
            "auction_duration_hours": 24
        }
        
        response = session.post(f"{BASE_URL}/api/listings", json=auction_data)
        assert response.status_code == 400
        print("✓ Auction correctly rejects invalid starting price")


class TestBidding:
    """Bidding functionality tests"""
    
    @pytest.fixture
    def auction_with_bidder(self):
        """Create auction and a separate bidder"""
        # Create seller wallet and auction
        seller_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        seller_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": seller_wallet["address"], "username": "TEST_seller"}
        ).json()
        
        seller_session = requests.Session()
        seller_session.headers.update({
            "Authorization": f"Bearer {seller_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create auction
        auction_data = {
            "title": "TEST_Bidding Auction",
            "description": "Auction for bidding tests",
            "price_xrp": 5.0,
            "category": "art",
            "listing_type": "auction",
            "starting_price": 5.0,
            "bid_increment": 1.0,
            "auction_duration_hours": 24
        }
        auction_response = seller_session.post(f"{BASE_URL}/api/listings", json=auction_data)
        auction = auction_response.json()
        
        # Create bidder wallet
        bidder_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        bidder_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": bidder_wallet["address"], "username": "TEST_bidder"}
        ).json()
        
        bidder_session = requests.Session()
        bidder_session.headers.update({
            "Authorization": f"Bearer {bidder_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        return {
            "auction": auction,
            "seller_session": seller_session,
            "seller_user": seller_auth["user"],
            "bidder_session": bidder_session,
            "bidder_user": bidder_auth["user"]
        }
    
    def test_place_valid_bid(self, auction_with_bidder):
        """Test placing a valid bid on auction"""
        auction = auction_with_bidder["auction"]
        bidder_session = auction_with_bidder["bidder_session"]
        
        bid_data = {
            "listing_id": auction["id"],
            "amount": 5.0  # Starting price
        }
        
        response = bidder_session.post(f"{BASE_URL}/api/bids", json=bid_data)
        assert response.status_code == 200
        data = response.json()
        assert data["amount"] == 5.0
        assert data["is_winning"] == True
        assert data["listing_id"] == auction["id"]
        print(f"✓ Bid placed successfully: {data['amount']} XRP")
        return data
    
    def test_bid_updates_listing(self, auction_with_bidder):
        """Test that bid updates listing current_bid and total_bids"""
        auction = auction_with_bidder["auction"]
        bidder_session = auction_with_bidder["bidder_session"]
        
        # Place bid
        bid_data = {"listing_id": auction["id"], "amount": 5.0}
        bidder_session.post(f"{BASE_URL}/api/bids", json=bid_data)
        
        # Fetch listing and verify update
        listing_response = requests.get(f"{BASE_URL}/api/listings/{auction['id']}")
        assert listing_response.status_code == 200
        listing = listing_response.json()
        
        assert listing["current_bid"] == 5.0
        assert listing["total_bids"] == 1
        assert listing["highest_bidder_id"] == auction_with_bidder["bidder_user"]["id"]
        print(f"✓ Listing updated with bid: current_bid={listing['current_bid']}, total_bids={listing['total_bids']}")
    
    def test_bid_below_minimum_rejected(self, auction_with_bidder):
        """Test that bid below minimum is rejected"""
        auction = auction_with_bidder["auction"]
        bidder_session = auction_with_bidder["bidder_session"]
        
        # First place a valid bid
        bidder_session.post(f"{BASE_URL}/api/bids", json={"listing_id": auction["id"], "amount": 5.0})
        
        # Try to place lower bid (should fail)
        low_bid = {"listing_id": auction["id"], "amount": 4.0}
        response = bidder_session.post(f"{BASE_URL}/api/bids", json=low_bid)
        assert response.status_code == 400
        print("✓ Low bid correctly rejected")
    
    def test_seller_cannot_bid_own_auction(self, auction_with_bidder):
        """Test that seller cannot bid on their own auction"""
        auction = auction_with_bidder["auction"]
        seller_session = auction_with_bidder["seller_session"]
        
        bid_data = {"listing_id": auction["id"], "amount": 10.0}
        response = seller_session.post(f"{BASE_URL}/api/bids", json=bid_data)
        assert response.status_code == 400
        assert "own auction" in response.json().get("detail", "").lower()
        print("✓ Seller correctly prevented from bidding on own auction")
    
    def test_bid_on_fixed_price_rejected(self, auction_with_bidder):
        """Test that bidding on fixed price listing is rejected"""
        bidder_session = auction_with_bidder["bidder_session"]
        seller_session = auction_with_bidder["seller_session"]
        
        # Create fixed price listing
        fixed_listing = seller_session.post(f"{BASE_URL}/api/listings", json={
            "title": "TEST_Fixed Price No Bid",
            "description": "Cannot bid on this",
            "price_xrp": 100.0,
            "category": "electronics",
            "listing_type": "fixed_price"
        }).json()
        
        # Try to bid
        bid_data = {"listing_id": fixed_listing["id"], "amount": 100.0}
        response = bidder_session.post(f"{BASE_URL}/api/bids", json=bid_data)
        assert response.status_code == 400
        assert "not an auction" in response.json().get("detail", "").lower()
        print("✓ Bidding on fixed price listing correctly rejected")


class TestBidHistory:
    """Bid history tests"""
    
    @pytest.fixture
    def auction_with_multiple_bids(self):
        """Create auction with multiple bids from different users"""
        # Create seller
        seller_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        seller_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": seller_wallet["address"], "username": "TEST_history_seller"}
        ).json()
        
        seller_session = requests.Session()
        seller_session.headers.update({
            "Authorization": f"Bearer {seller_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create auction
        auction = seller_session.post(f"{BASE_URL}/api/listings", json={
            "title": "TEST_Bid History Auction",
            "description": "Auction for bid history tests",
            "price_xrp": 10.0,
            "category": "gaming",
            "listing_type": "auction",
            "starting_price": 10.0,
            "bid_increment": 5.0,
            "auction_duration_hours": 24
        }).json()
        
        # Create multiple bidders and place bids
        bids = []
        for i in range(3):
            bidder_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
            bidder_auth = requests.post(
                f"{BASE_URL}/api/auth/connect",
                json={"wallet_address": bidder_wallet["address"], "username": f"TEST_bidder_{i}"}
            ).json()
            
            bidder_session = requests.Session()
            bidder_session.headers.update({
                "Authorization": f"Bearer {bidder_auth['access_token']}",
                "Content-Type": "application/json"
            })
            
            bid_amount = 10.0 + (i * 5.0)  # 10, 15, 20
            bid_response = bidder_session.post(f"{BASE_URL}/api/bids", json={
                "listing_id": auction["id"],
                "amount": bid_amount
            })
            if bid_response.status_code == 200:
                bids.append(bid_response.json())
        
        return {"auction": auction, "bids": bids}
    
    def test_get_bid_history(self, auction_with_multiple_bids):
        """Test fetching bid history for a listing"""
        auction = auction_with_multiple_bids["auction"]
        
        response = requests.get(f"{BASE_URL}/api/bids/listing/{auction['id']}")
        assert response.status_code == 200
        bids = response.json()
        
        assert len(bids) >= 3
        # Bids should be sorted by created_at descending (newest first)
        assert bids[0]["amount"] >= bids[-1]["amount"]
        # First bid should be marked as winning
        assert bids[0]["is_winning"] == True
        print(f"✓ Bid history returned {len(bids)} bids, highest: {bids[0]['amount']} XRP")


class TestListingTypeFilters:
    """Marketplace listing type filter tests"""
    
    @pytest.fixture
    def mixed_listings(self):
        """Create both fixed price and auction listings"""
        wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": wallet["address"], "username": "TEST_filter_seller"}
        ).json()
        
        session = requests.Session()
        session.headers.update({
            "Authorization": f"Bearer {auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create fixed price listing
        fixed = session.post(f"{BASE_URL}/api/listings", json={
            "title": "TEST_Filter Fixed",
            "description": "Fixed price for filter test",
            "price_xrp": 25.0,
            "category": "fashion",
            "listing_type": "fixed_price"
        }).json()
        
        # Create auction listing
        auction = session.post(f"{BASE_URL}/api/listings", json={
            "title": "TEST_Filter Auction",
            "description": "Auction for filter test",
            "price_xrp": 15.0,
            "category": "jewelry",
            "listing_type": "auction",
            "starting_price": 15.0,
            "bid_increment": 2.0,
            "auction_duration_hours": 24
        }).json()
        
        return {"fixed": fixed, "auction": auction}
    
    def test_filter_all_listings(self, mixed_listings):
        """Test fetching all listings (no filter)"""
        response = requests.get(f"{BASE_URL}/api/listings")
        assert response.status_code == 200
        listings = response.json()
        assert len(listings) > 0
        print(f"✓ All listings returned: {len(listings)} items")
    
    def test_filter_fixed_price_only(self, mixed_listings):
        """Test filtering for fixed price listings only"""
        response = requests.get(f"{BASE_URL}/api/listings?listing_type=fixed_price")
        assert response.status_code == 200
        listings = response.json()
        
        for listing in listings:
            assert listing["listing_type"] == "fixed_price"
        print(f"✓ Fixed price filter returned {len(listings)} items")
    
    def test_filter_auctions_only(self, mixed_listings):
        """Test filtering for auction listings only"""
        response = requests.get(f"{BASE_URL}/api/listings?listing_type=auction")
        assert response.status_code == 200
        listings = response.json()
        
        for listing in listings:
            assert listing["listing_type"] == "auction"
            assert listing.get("auction_end_time") is not None
        print(f"✓ Auction filter returned {len(listings)} items")


class TestAuctionEndpoints:
    """Auction-specific endpoint tests"""
    
    def test_get_active_auctions(self):
        """Test /auctions/active endpoint"""
        response = requests.get(f"{BASE_URL}/api/auctions/active")
        assert response.status_code == 200
        auctions = response.json()
        
        for auction in auctions:
            assert auction["listing_type"] == "auction"
            assert auction["status"] == "active"
        print(f"✓ Active auctions endpoint returned {len(auctions)} auctions")
    
    def test_get_ending_soon_auctions(self):
        """Test /auctions/ending-soon endpoint"""
        response = requests.get(f"{BASE_URL}/api/auctions/ending-soon")
        assert response.status_code == 200
        auctions = response.json()
        print(f"✓ Ending soon auctions endpoint returned {len(auctions)} auctions")


class TestAuctionEnd:
    """Auction ending tests"""
    
    @pytest.fixture
    def auction_ready_to_end(self):
        """Create auction with a bid ready to end"""
        # Create seller
        seller_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        seller_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": seller_wallet["address"], "username": "TEST_end_seller"}
        ).json()
        
        seller_session = requests.Session()
        seller_session.headers.update({
            "Authorization": f"Bearer {seller_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create auction with 1 hour duration
        auction = seller_session.post(f"{BASE_URL}/api/listings", json={
            "title": "TEST_End Auction",
            "description": "Auction to test ending",
            "price_xrp": 20.0,
            "category": "sports",
            "listing_type": "auction",
            "starting_price": 20.0,
            "bid_increment": 5.0,
            "auction_duration_hours": 1
        }).json()
        
        # Create bidder and place bid
        bidder_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        bidder_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": bidder_wallet["address"], "username": "TEST_end_bidder"}
        ).json()
        
        bidder_session = requests.Session()
        bidder_session.headers.update({
            "Authorization": f"Bearer {bidder_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        bid = bidder_session.post(f"{BASE_URL}/api/bids", json={
            "listing_id": auction["id"],
            "amount": 25.0
        }).json()
        
        return {
            "auction": auction,
            "seller_session": seller_session,
            "bidder_session": bidder_session,
            "bid": bid
        }
    
    def test_end_auction_by_seller(self, auction_ready_to_end):
        """Test seller can end their auction"""
        auction = auction_ready_to_end["auction"]
        seller_session = auction_ready_to_end["seller_session"]
        
        response = seller_session.post(f"{BASE_URL}/api/auctions/{auction['id']}/end")
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] == True
        assert data["winner"] is not None
        assert data["winner"]["winning_bid"] == 25.0
        print(f"✓ Auction ended successfully, winner bid: {data['winner']['winning_bid']} XRP")
    
    def test_non_seller_cannot_end_auction(self, auction_ready_to_end):
        """Test non-seller cannot end auction"""
        auction = auction_ready_to_end["auction"]
        bidder_session = auction_ready_to_end["bidder_session"]
        
        response = bidder_session.post(f"{BASE_URL}/api/auctions/{auction['id']}/end")
        assert response.status_code == 403
        print("✓ Non-seller correctly prevented from ending auction")


# Cleanup test data
class TestCleanup:
    """Cleanup test data"""
    
    def test_cleanup_test_listings(self):
        """Note: Test listings with TEST_ prefix should be cleaned up"""
        # In production, implement cleanup logic
        print("✓ Test cleanup noted - TEST_ prefixed data should be cleaned periodically")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
