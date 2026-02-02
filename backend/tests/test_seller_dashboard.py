"""
Backend API Tests for XRPL Marketplace - Seller Dashboard Feature
Tests: Dashboard endpoint, stats cards, listings overview, monthly performance, recent orders
"""
import pytest
import requests
import os
import time
from datetime import datetime, timezone

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# ===================== SELLER DASHBOARD TESTS =====================

class TestSellerDashboardEndpoint:
    """Test /api/seller/dashboard endpoint"""
    
    @pytest.fixture
    def authenticated_seller(self):
        """Create authenticated seller session with wallet"""
        wallet_response = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate")
        assert wallet_response.status_code == 200
        wallet_data = wallet_response.json()
        
        connect_response = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": wallet_data["address"], "username": "TEST_dashboard_seller"}
        )
        assert connect_response.status_code == 200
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
    
    def test_dashboard_requires_authentication(self):
        """Test that /api/seller/dashboard requires authentication"""
        response = requests.get(f"{BASE_URL}/api/seller/dashboard")
        assert response.status_code == 401
        print("✓ Dashboard correctly requires authentication")
    
    def test_dashboard_returns_correct_structure(self, authenticated_seller):
        """Test that dashboard returns correct data structure"""
        session = authenticated_seller["session"]
        
        response = session.get(f"{BASE_URL}/api/seller/dashboard")
        assert response.status_code == 200
        data = response.json()
        
        # Verify top-level structure
        assert "summary" in data, "Missing 'summary' in response"
        assert "listings" in data, "Missing 'listings' in response"
        assert "recent_orders" in data, "Missing 'recent_orders' in response"
        assert "monthly_breakdown" in data, "Missing 'monthly_breakdown' in response"
        
        print("✓ Dashboard returns correct top-level structure")
        return data
    
    def test_dashboard_summary_structure(self, authenticated_seller):
        """Test that summary section has all required fields"""
        session = authenticated_seller["session"]
        
        response = session.get(f"{BASE_URL}/api/seller/dashboard")
        assert response.status_code == 200
        data = response.json()
        
        summary = data["summary"]
        
        # Verify summary fields (stats cards)
        required_fields = [
            "total_orders",
            "completed_orders",
            "pending_orders",
            "total_revenue_xrp",
            "total_fees_paid_xrp",
            "net_earnings_xrp",
            "platform_fee_percent"
        ]
        
        for field in required_fields:
            assert field in summary, f"Missing '{field}' in summary"
        
        # Verify types
        assert isinstance(summary["total_orders"], int)
        assert isinstance(summary["completed_orders"], int)
        assert isinstance(summary["pending_orders"], int)
        assert isinstance(summary["total_revenue_xrp"], (int, float))
        assert isinstance(summary["total_fees_paid_xrp"], (int, float))
        assert isinstance(summary["net_earnings_xrp"], (int, float))
        assert isinstance(summary["platform_fee_percent"], (int, float))
        
        print(f"✓ Summary structure correct: {summary}")
    
    def test_dashboard_listings_structure(self, authenticated_seller):
        """Test that listings section has all required fields"""
        session = authenticated_seller["session"]
        
        response = session.get(f"{BASE_URL}/api/seller/dashboard")
        assert response.status_code == 200
        data = response.json()
        
        listings = data["listings"]
        
        # Verify listings fields
        required_fields = [
            "total",
            "active",
            "pending_bond",
            "sold",
            "bonds_locked_xrp"
        ]
        
        for field in required_fields:
            assert field in listings, f"Missing '{field}' in listings"
        
        # Verify types
        assert isinstance(listings["total"], int)
        assert isinstance(listings["active"], int)
        assert isinstance(listings["pending_bond"], int)
        assert isinstance(listings["sold"], int)
        assert isinstance(listings["bonds_locked_xrp"], (int, float))
        
        print(f"✓ Listings structure correct: {listings}")
    
    def test_dashboard_recent_orders_structure(self, authenticated_seller):
        """Test that recent_orders is a list with correct structure"""
        session = authenticated_seller["session"]
        
        response = session.get(f"{BASE_URL}/api/seller/dashboard")
        assert response.status_code == 200
        data = response.json()
        
        recent_orders = data["recent_orders"]
        
        # Should be a list
        assert isinstance(recent_orders, list), "recent_orders should be a list"
        
        # If there are orders, verify structure
        if len(recent_orders) > 0:
            order = recent_orders[0]
            expected_fields = ["id", "listing_title", "price_xrp", "status", "created_at"]
            for field in expected_fields:
                assert field in order, f"Missing '{field}' in order"
        
        print(f"✓ Recent orders structure correct: {len(recent_orders)} orders")
    
    def test_dashboard_monthly_breakdown_structure(self, authenticated_seller):
        """Test that monthly_breakdown is a list with correct structure"""
        session = authenticated_seller["session"]
        
        response = session.get(f"{BASE_URL}/api/seller/dashboard")
        assert response.status_code == 200
        data = response.json()
        
        monthly_breakdown = data["monthly_breakdown"]
        
        # Should be a list
        assert isinstance(monthly_breakdown, list), "monthly_breakdown should be a list"
        
        # If there are months, verify structure
        if len(monthly_breakdown) > 0:
            month = monthly_breakdown[0]
            expected_fields = ["month", "revenue_xrp", "fees_xrp", "net_xrp", "orders"]
            for field in expected_fields:
                assert field in month, f"Missing '{field}' in monthly breakdown"
        
        print(f"✓ Monthly breakdown structure correct: {len(monthly_breakdown)} months")


class TestSellerDashboardWithData:
    """Test dashboard with actual data (listings, orders)"""
    
    @pytest.fixture
    def seller_with_listing(self):
        """Create seller with an active listing"""
        # Create seller wallet
        wallet_response = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate")
        wallet_data = wallet_response.json()
        
        # Connect wallet
        connect_response = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": wallet_data["address"], "username": "TEST_dashboard_data_seller"}
        )
        auth_data = connect_response.json()
        
        session = requests.Session()
        session.headers.update({
            "Authorization": f"Bearer {auth_data['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create a listing
        listing_data = {
            "title": "TEST_Dashboard Item",
            "description": "Testing dashboard stats",
            "price_xrp": 100.0,
            "category": "electronics",
            "condition": "new",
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
    
    def test_dashboard_shows_pending_bond_listing(self, seller_with_listing):
        """Test that dashboard shows pending_bond listing count"""
        session = seller_with_listing["session"]
        
        response = session.get(f"{BASE_URL}/api/seller/dashboard")
        assert response.status_code == 200
        data = response.json()
        
        # Should have at least 1 pending_bond listing
        assert data["listings"]["pending_bond"] >= 1, "Should have at least 1 pending_bond listing"
        assert data["listings"]["total"] >= 1, "Should have at least 1 total listing"
        
        print(f"✓ Dashboard shows pending_bond listing: {data['listings']['pending_bond']}")
    
    def test_dashboard_updates_after_bond_payment(self, seller_with_listing):
        """Test that dashboard updates after paying bond"""
        session = seller_with_listing["session"]
        listing = seller_with_listing["listing"]
        
        # Get initial dashboard
        initial_response = session.get(f"{BASE_URL}/api/seller/dashboard")
        initial_data = initial_response.json()
        initial_active = initial_data["listings"]["active"]
        initial_pending = initial_data["listings"]["pending_bond"]
        initial_bonds_locked = initial_data["listings"]["bonds_locked_xrp"]
        
        # Pay bond
        pay_response = session.post(f"{BASE_URL}/api/listings/{listing['id']}/pay-bond")
        assert pay_response.status_code == 200
        
        # Get updated dashboard
        updated_response = session.get(f"{BASE_URL}/api/seller/dashboard")
        updated_data = updated_response.json()
        
        # Verify changes
        assert updated_data["listings"]["active"] == initial_active + 1, "Active listings should increase by 1"
        assert updated_data["listings"]["pending_bond"] == initial_pending - 1, "Pending bond should decrease by 1"
        assert updated_data["listings"]["bonds_locked_xrp"] == initial_bonds_locked + 10, "Bonds locked should increase by 10 XRP"
        
        print(f"✓ Dashboard updated after bond payment: active={updated_data['listings']['active']}, bonds_locked={updated_data['listings']['bonds_locked_xrp']} XRP")


class TestSellerDashboardWithOrders:
    """Test dashboard with orders"""
    
    @pytest.fixture
    def seller_with_order(self):
        """Create seller with an active listing and a completed order"""
        # Create seller
        seller_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        seller_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": seller_wallet["address"], "username": "TEST_order_seller"}
        ).json()
        
        seller_session = requests.Session()
        seller_session.headers.update({
            "Authorization": f"Bearer {seller_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create and activate listing
        listing = seller_session.post(f"{BASE_URL}/api/listings", json={
            "title": "TEST_Order Dashboard Item",
            "description": "Testing dashboard with orders",
            "price_xrp": 50.0,
            "category": "electronics",
            "listing_type": "fixed_price"
        }).json()
        
        seller_session.post(f"{BASE_URL}/api/listings/{listing['id']}/pay-bond")
        
        # Create buyer
        buyer_wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        buyer_auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": buyer_wallet["address"], "username": "TEST_order_buyer"}
        ).json()
        
        buyer_session = requests.Session()
        buyer_session.headers.update({
            "Authorization": f"Bearer {buyer_auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        # Create order
        order = buyer_session.post(f"{BASE_URL}/api/orders", json={
            "listing_id": listing["id"],
            "shipping_address": "123 Test St, Test City"
        }).json()
        
        return {
            "seller_session": seller_session,
            "buyer_session": buyer_session,
            "listing": listing,
            "order": order
        }
    
    def test_dashboard_shows_order_in_recent_orders(self, seller_with_order):
        """Test that dashboard shows order in recent_orders"""
        seller_session = seller_with_order["seller_session"]
        order = seller_with_order["order"]
        
        response = seller_session.get(f"{BASE_URL}/api/seller/dashboard")
        assert response.status_code == 200
        data = response.json()
        
        # Should have at least 1 order
        assert data["summary"]["total_orders"] >= 1, "Should have at least 1 order"
        
        # Check recent_orders contains our order
        order_ids = [o["id"] for o in data["recent_orders"]]
        assert order["id"] in order_ids, "Order should appear in recent_orders"
        
        print(f"✓ Dashboard shows order in recent_orders: {len(data['recent_orders'])} orders")
    
    def test_dashboard_shows_pending_order(self, seller_with_order):
        """Test that dashboard shows pending order count"""
        seller_session = seller_with_order["seller_session"]
        
        response = seller_session.get(f"{BASE_URL}/api/seller/dashboard")
        assert response.status_code == 200
        data = response.json()
        
        # Should have at least 1 pending order
        assert data["summary"]["pending_orders"] >= 1, "Should have at least 1 pending order"
        
        print(f"✓ Dashboard shows pending orders: {data['summary']['pending_orders']}")


class TestDashboardEmptyState:
    """Test dashboard with no data (empty state)"""
    
    def test_dashboard_empty_state(self):
        """Test dashboard returns zeros for new seller with no data"""
        # Create new seller
        wallet = requests.post(f"{BASE_URL}/api/xrpl/wallet/generate").json()
        auth = requests.post(
            f"{BASE_URL}/api/auth/connect",
            json={"wallet_address": wallet["address"], "username": "TEST_empty_dashboard_seller"}
        ).json()
        
        session = requests.Session()
        session.headers.update({
            "Authorization": f"Bearer {auth['access_token']}",
            "Content-Type": "application/json"
        })
        
        response = session.get(f"{BASE_URL}/api/seller/dashboard")
        assert response.status_code == 200
        data = response.json()
        
        # Verify empty state values
        assert data["summary"]["total_orders"] == 0
        assert data["summary"]["completed_orders"] == 0
        assert data["summary"]["pending_orders"] == 0
        assert data["summary"]["total_revenue_xrp"] == 0
        assert data["summary"]["net_earnings_xrp"] == 0
        assert data["listings"]["total"] == 0
        assert data["listings"]["active"] == 0
        assert len(data["recent_orders"]) == 0
        assert len(data["monthly_breakdown"]) == 0
        
        print("✓ Dashboard correctly shows empty state for new seller")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
