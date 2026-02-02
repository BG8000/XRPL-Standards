"""
Backend API Tests for XRPL Marketplace - Seller Bond & Auction Auto-End Features
Tests: Bond configuration, bond payment, bond release, pending_bond status, /my/bonds endpoint, auto-end notifications
"""
import pytest
import requests
import os
import time
from datetime import datetime, timezone, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# ===================== SELLER BOND TESTS =====================

class TestBondConfiguration:
    """Test bond configuration endpoint"""
    
    def test_get_bond_config(self):
        """Test /config/bond endpoint returns bond configuration"""
        response = requests.get(f"{BASE_URL}/api/config/bond")
        assert response.status_code == 200
        data = response.json()
        
        # Verify bond config structure
        assert "bond_amount_xrp" in data
        assert "platform_fee_percent" in data
        assert data["bond_amount_xrp"] == 10  # Default is 10 XRP
        assert data["platform_fee_percent"] == 2.5  # Default is 2.5%
        print(f"✓ Bond config: {data['bond_amount_xrp']} XRP bond, {data['platform_fee_percent']}% fee")


class TestListingCreationWithBond:
    """Test that new listings start with pending_bond status"""
    
    @pytest.fixture
    def authenticated_seller(self):
        """Create authenticated seller session"""
        wallet_response = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate")
        wallet_data = wallet_response.json()
        
        connect_response = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": wallet_data["address"], "username": "TEST_bond_seller"}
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
    
    def test_fixed_price_listing_starts_pending_bond(self, authenticated_seller):
        """Test that fixed price listing starts with status 'pending_bond'"""
        session = authenticated_seller["session"]
        
        listing_data = {
            "title": "TEST_Bond Fixed Price Item",
            "description": "Testing bond requirement for fixed price",
            "price_xrp": 100.0,
            "category": "electronics",
            "condition": "new",
            "listing_type": "fixed_price",
            "shipping_info": "Ships worldwide"
        }
        
        response = session.post(f"{BASE_URL}/api/listings", json=listing_data)
        assert response.status_code == 200
        data = response.json()
        
        # Verify listing starts with pending_bond status
        assert data["status"] == "pending_bond", f"Expected 'pending_bond', got '{data['status']}'"
        assert data["bond_status"] == "pending", f"Expected bond_status 'pending', got '{data['bond_status']}'"
        assert data["bond_amount"] == 10, f"Expected bond_amount 10, got {data['bond_amount']}"
        assert data["bond_tx_hash"] is None
        
        print(f"✓ Fixed price listing created with status='pending_bond', bond_amount={data['bond_amount']} XRP")
        return data
    
    def test_auction_listing_starts_pending_bond(self, authenticated_seller):
        """Test that auction listing starts with status 'pending_bond'"""
        session = authenticated_seller["session"]
        
        auction_data = {
            "title": "TEST_Bond Auction Item",
            "description": "Testing bond requirement for auction",
            "price_xrp": 50.0,
            "category": "collectibles",
            "condition": "like_new",
            "listing_type": "auction",
            "starting_price": 50.0,
            "reserve_price": 100.0,
            "bid_increment": 5.0,
            "auction_duration_hours": 24
        }
        
        response = session.post(f"{BASE_URL}/api/listings", json=auction_data)
        assert response.status_code == 200
        data = response.json()
        
        # Verify auction starts with pending_bond status
        assert data["status"] == "pending_bond", f"Expected 'pending_bond', got '{data['status']}'"
        assert data["bond_status"] == "pending"
        assert data["bond_amount"] == 10
        assert data["listing_type"] == "auction"
        
        print(f"✓ Auction listing created with status='pending_bond', bond_amount={data['bond_amount']} XRP")
        return data
    
    def test_pending_bond_listing_not_in_active_listings(self, authenticated_seller):
        """Test that pending_bond listings don't appear in active listings"""
        session = authenticated_seller["session"]
        
        # Create a pending_bond listing
        listing_data = {
            "title": "TEST_Hidden Pending Bond",
            "description": "Should not appear in active listings",
            "price_xrp": 75.0,
            "category": "fashion",
            "listing_type": "fixed_price"
        }
        
        create_response = session.post(f"{BASE_URL}/api/listings", json=listing_data)
        created_listing = create_response.json()
        
        # Fetch active listings (public endpoint)
        listings_response = requests.get(f"{BASE_URL}/api/listings")
        assert listings_response.status_code == 200
        listings = listings_response.json()
        
        # Verify our pending_bond listing is NOT in the active listings
        listing_ids = [l["id"] for l in listings]
        assert created_listing["id"] not in listing_ids, "Pending bond listing should not appear in active listings"
        
        print("✓ Pending bond listing correctly hidden from active listings")


class TestBondPayment:
    """Test bond payment functionality"""
    
    @pytest.fixture
    def seller_with_pending_listing(self):
        """Create seller with a pending_bond listing"""
        wallet_response = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate")
        wallet_data = wallet_response.json()
        
        connect_response = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": wallet_data["address"], "username": "TEST_bond_payer"}
        )
        auth_data = connect_response.json()
        
        session = requests.Session()
        session.headers.update({
            "Authorization": f"Bearer {auth_data['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create pending listing
        listing_data = {
            "title": "TEST_Pay Bond Listing",
            "description": "Listing to test bond payment",
            "price_xrp": 200.0,
            "category": "electronics",
            "listing_type": "fixed_price"
        }
        
        listing_response = session.post(f"{BASE_URL}/api/listings", json=listing_data)
        listing = listing_response.json()
        
        return {
            "session": session,
            "wallet": wallet_data,
            "user": auth_data["user"],
            "listing": listing
        }
    
    def test_pay_bond_activates_listing(self, seller_with_pending_listing):
        """Test that paying bond changes status to 'active' and bond_status to 'locked'"""
        session = seller_with_pending_listing["session"]
        listing = seller_with_pending_listing["listing"]
        
        # Verify listing is pending_bond
        assert listing["status"] == "pending_bond"
        
        # Pay the bond
        response = session.post(f"{BASE_URL}/api/listings/{listing['id']}/pay-bond")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response
        assert data["success"] == True
        assert "Bond of 10" in data["message"] or "10 XRP" in data["message"]
        
        # Verify listing is now active with locked bond
        updated_listing = data["listing"]
        assert updated_listing["status"] == "active", f"Expected 'active', got '{updated_listing['status']}'"
        assert updated_listing["bond_status"] == "locked", f"Expected 'locked', got '{updated_listing['bond_status']}'"
        assert updated_listing["bond_tx_hash"] is not None
        
        print(f"✓ Bond paid successfully. Listing status='active', bond_status='locked', tx_hash={updated_listing['bond_tx_hash'][:20]}...")
        return updated_listing
    
    def test_pay_bond_with_custom_tx_hash(self, seller_with_pending_listing):
        """Test paying bond with a custom transaction hash"""
        session = seller_with_pending_listing["session"]
        listing = seller_with_pending_listing["listing"]
        
        custom_tx_hash = "CUSTOM_TX_HASH_12345"
        response = session.post(f"{BASE_URL}/api/listings/{listing['id']}/pay-bond?tx_hash={custom_tx_hash}")
        assert response.status_code == 200
        data = response.json()
        
        assert data["listing"]["bond_tx_hash"] == custom_tx_hash
        print(f"✓ Bond paid with custom tx_hash: {custom_tx_hash}")
    
    def test_cannot_pay_bond_twice(self, seller_with_pending_listing):
        """Test that bond cannot be paid twice"""
        session = seller_with_pending_listing["session"]
        listing = seller_with_pending_listing["listing"]
        
        # Pay bond first time
        first_response = session.post(f"{BASE_URL}/api/listings/{listing['id']}/pay-bond")
        assert first_response.status_code == 200
        
        # Try to pay again
        second_response = session.post(f"{BASE_URL}/api/listings/{listing['id']}/pay-bond")
        assert second_response.status_code == 400
        assert "not pending bond" in second_response.json().get("detail", "").lower()
        
        print("✓ Correctly rejected duplicate bond payment")
    
    def test_non_owner_cannot_pay_bond(self, seller_with_pending_listing):
        """Test that non-owner cannot pay bond for a listing"""
        listing = seller_with_pending_listing["listing"]
        
        # Create another user
        other_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        other_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": other_wallet["address"], "username": "TEST_other_user"}
        ).json()
        
        other_session = requests.Session()
        other_session.headers.update({
            "Authorization": f"Bearer {other_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Try to pay bond as non-owner
        response = other_session.post(f"{BASE_URL}/api/listings/{listing['id']}/pay-bond")
        assert response.status_code == 403
        
        print("✓ Non-owner correctly prevented from paying bond")


class TestBondRelease:
    """Test bond release functionality"""
    
    @pytest.fixture
    def seller_with_active_listing(self):
        """Create seller with an active listing (bond already paid)"""
        wallet_response = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate")
        wallet_data = wallet_response.json()
        
        connect_response = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": wallet_data["address"], "username": "TEST_bond_releaser"}
        )
        auth_data = connect_response.json()
        
        session = requests.Session()
        session.headers.update({
            "Authorization": f"Bearer {auth_data['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create and activate listing
        listing_data = {
            "title": "TEST_Release Bond Listing",
            "description": "Listing to test bond release",
            "price_xrp": 150.0,
            "category": "art",
            "listing_type": "fixed_price"
        }
        
        listing_response = session.post(f"{BASE_URL}/api/listings", json=listing_data)
        listing = listing_response.json()
        
        # Pay bond to activate
        session.post(f"{BASE_URL}/api/listings/{listing['id']}/pay-bond")
        
        # Fetch updated listing
        updated_listing = requests.get(f"{BASE_URL}/api/listings/{listing['id']}").json()
        
        return {
            "session": session,
            "wallet": wallet_data,
            "user": auth_data["user"],
            "listing": updated_listing
        }
    
    def test_cannot_release_bond_on_active_listing(self, seller_with_active_listing):
        """Test that bond cannot be released while listing is still active"""
        session = seller_with_active_listing["session"]
        listing = seller_with_active_listing["listing"]
        
        # Try to release bond on active listing
        response = session.post(f"{BASE_URL}/api/listings/{listing['id']}/release-bond")
        assert response.status_code == 400
        
        print("✓ Correctly prevented bond release on active listing")


class TestMyBondsEndpoint:
    """Test /my/bonds endpoint"""
    
    @pytest.fixture
    def seller_with_multiple_listings(self):
        """Create seller with multiple listings in different bond states"""
        wallet_response = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate")
        wallet_data = wallet_response.json()
        
        connect_response = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": wallet_data["address"], "username": "TEST_bonds_summary"}
        )
        auth_data = connect_response.json()
        
        session = requests.Session()
        session.headers.update({
            "Authorization": f"Bearer {auth_data['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create pending listing (bond not paid)
        pending_listing = session.post(f"{BASE_URL}/api/listings", json={
            "title": "TEST_Pending Bond 1",
            "description": "Pending bond listing",
            "price_xrp": 50.0,
            "category": "electronics",
            "listing_type": "fixed_price"
        }).json()
        
        # Create and activate listing (bond locked)
        active_listing = session.post(f"{BASE_URL}/api/listings", json={
            "title": "TEST_Active Bond 1",
            "description": "Active listing with locked bond",
            "price_xrp": 75.0,
            "category": "fashion",
            "listing_type": "fixed_price"
        }).json()
        session.post(f"{BASE_URL}/api/listings/{active_listing['id']}/pay-bond")
        
        # Create another active listing
        active_listing2 = session.post(f"{BASE_URL}/api/listings", json={
            "title": "TEST_Active Bond 2",
            "description": "Another active listing",
            "price_xrp": 100.0,
            "category": "art",
            "listing_type": "fixed_price"
        }).json()
        session.post(f"{BASE_URL}/api/listings/{active_listing2['id']}/pay-bond")
        
        return {
            "session": session,
            "user": auth_data["user"],
            "pending_listing": pending_listing,
            "active_listings": [active_listing, active_listing2]
        }
    
    def test_my_bonds_returns_summary(self, seller_with_multiple_listings):
        """Test /my/bonds returns correct bond summary"""
        session = seller_with_multiple_listings["session"]
        
        response = session.get(f"{BASE_URL}/api/my/bonds")
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "total_locked_xrp" in data
        assert "total_released_xrp" in data
        assert "pending_bonds" in data
        assert "locked_bonds" in data
        assert "bond_amount_per_listing" in data
        
        # Verify values (2 active listings with locked bonds, 1 pending)
        assert data["locked_bonds"] >= 2, f"Expected at least 2 locked bonds, got {data['locked_bonds']}"
        assert data["pending_bonds"] >= 1, f"Expected at least 1 pending bond, got {data['pending_bonds']}"
        assert data["total_locked_xrp"] >= 20, f"Expected at least 20 XRP locked, got {data['total_locked_xrp']}"
        assert data["bond_amount_per_listing"] == 10
        
        print(f"✓ Bond summary: {data['locked_bonds']} locked ({data['total_locked_xrp']} XRP), {data['pending_bonds']} pending")
    
    def test_my_bonds_requires_auth(self):
        """Test /my/bonds requires authentication"""
        response = requests.get(f"{BASE_URL}/api/my/bonds")
        assert response.status_code == 401
        print("✓ /my/bonds correctly requires authentication")


# ===================== AUCTION AUTO-END TESTS =====================

class TestAuctionAutoEnd:
    """Test auction auto-end background task functionality"""
    
    def test_auction_end_time_set_after_bond_payment(self):
        """Test that auction end time is set correctly after bond payment"""
        # Create seller
        wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": wallet["address"], "username": "TEST_autoend_seller"}
        ).json()
        
        session = requests.Session()
        session.headers.update({
            "Authorization": f"Bearer {auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create auction with 24 hour duration (default)
        auction_data = {
            "title": "TEST_AutoEnd Auction",
            "description": "Testing auto-end functionality",
            "price_xrp": 25.0,
            "category": "gaming",
            "listing_type": "auction",
            "starting_price": 25.0,
            "bid_increment": 2.0,
            "auction_duration_hours": 24
        }
        
        create_response = session.post(f"{BASE_URL}/api/listings", json=auction_data)
        auction = create_response.json()
        
        # Auction end time should be set at creation
        assert auction["auction_end_time"] is not None
        
        # Pay bond to activate
        pay_response = session.post(f"{BASE_URL}/api/listings/{auction['id']}/pay-bond")
        assert pay_response.status_code == 200
        
        # Fetch updated auction
        updated_auction = requests.get(f"{BASE_URL}/api/listings/{auction['id']}").json()
        
        # Verify auction is active with end time
        assert updated_auction["status"] == "active"
        assert updated_auction["auction_end_time"] is not None
        
        # Parse end time and verify it's approximately 24 hours from now
        # Note: auction_duration_hours is not stored in DB, defaults to 24 on bond payment
        end_time = datetime.fromisoformat(updated_auction["auction_end_time"].replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        time_diff = (end_time - now).total_seconds()
        
        # Should be approximately 24 hours (86400 seconds) with some tolerance
        assert 86000 < time_diff < 87000, f"Expected ~86400 seconds, got {time_diff}"
        
        print(f"✓ Auction end time set correctly: {updated_auction['auction_end_time']}")
    
    def test_winner_notification_created_on_auction_end(self):
        """Test that winner receives notification when auction ends manually"""
        # Create seller
        seller_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        seller_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": seller_wallet["address"], "username": "TEST_notify_seller"}
        ).json()
        
        seller_session = requests.Session()
        seller_session.headers.update({
            "Authorization": f"Bearer {seller_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create and activate auction
        auction = seller_session.post(f"{BASE_URL}/api/listings", json={
            "title": "TEST_Notification Auction",
            "description": "Testing winner notification",
            "price_xrp": 30.0,
            "category": "collectibles",
            "listing_type": "auction",
            "starting_price": 30.0,
            "bid_increment": 5.0,
            "auction_duration_hours": 24
        }).json()
        
        seller_session.post(f"{BASE_URL}/api/listings/{auction['id']}/pay-bond")
        
        # Create bidder and place bid
        bidder_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        bidder_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": bidder_wallet["address"], "username": "TEST_notify_bidder"}
        ).json()
        
        bidder_session = requests.Session()
        bidder_session.headers.update({
            "Authorization": f"Bearer {bidder_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Place winning bid
        bid_response = bidder_session.post(f"{BASE_URL}/api/bids", json={
            "listing_id": auction["id"],
            "amount": 35.0
        })
        assert bid_response.status_code == 200
        
        # End auction manually (seller)
        end_response = seller_session.post(f"{BASE_URL}/api/auctions/{auction['id']}/end")
        assert end_response.status_code == 200
        end_data = end_response.json()
        
        assert end_data["success"] == True
        assert end_data["winner"] is not None
        assert end_data["winner"]["winning_bid"] == 35.0
        
        # Check bidder's notifications
        notifications_response = bidder_session.get(f"{BASE_URL}/api/notifications")
        assert notifications_response.status_code == 200
        notifications = notifications_response.json()
        
        # Find auction_won notification
        won_notifications = [n for n in notifications if n["type"] == "auction_won"]
        assert len(won_notifications) > 0, "Winner should receive auction_won notification"
        
        won_notification = won_notifications[0]
        assert "won" in won_notification["title"].lower()
        assert auction["title"] in won_notification["message"] or "35" in won_notification["message"]
        
        print(f"✓ Winner notification created: '{won_notification['title']}'")


class TestBiddingOnPendingBondListing:
    """Test that bidding is not allowed on pending_bond listings"""
    
    def test_cannot_bid_on_pending_bond_auction(self):
        """Test that users cannot bid on auctions that haven't paid bond"""
        # Create seller with pending auction
        seller_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        seller_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": seller_wallet["address"], "username": "TEST_pending_auction_seller"}
        ).json()
        
        seller_session = requests.Session()
        seller_session.headers.update({
            "Authorization": f"Bearer {seller_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create auction but DON'T pay bond
        auction = seller_session.post(f"{BASE_URL}/api/listings", json={
            "title": "TEST_Pending Auction No Bid",
            "description": "Cannot bid on this",
            "price_xrp": 40.0,
            "category": "art",
            "listing_type": "auction",
            "starting_price": 40.0,
            "bid_increment": 5.0,
            "auction_duration_hours": 24
        }).json()
        
        assert auction["status"] == "pending_bond"
        
        # Create bidder
        bidder_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        bidder_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": bidder_wallet["address"], "username": "TEST_blocked_bidder"}
        ).json()
        
        bidder_session = requests.Session()
        bidder_session.headers.update({
            "Authorization": f"Bearer {bidder_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Try to bid on pending_bond auction
        bid_response = bidder_session.post(f"{BASE_URL}/api/bids", json={
            "listing_id": auction["id"],
            "amount": 45.0
        })
        
        # Should be rejected because auction is not active
        assert bid_response.status_code == 400
        assert "not active" in bid_response.json().get("detail", "").lower()
        
        print("✓ Correctly prevented bidding on pending_bond auction")


class TestCleanup:
    """Cleanup test data"""
    
    def test_cleanup_note(self):
        """Note: Test data with TEST_ prefix should be cleaned periodically"""
        print("✓ Test cleanup noted - TEST_ prefixed data should be cleaned periodically")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
