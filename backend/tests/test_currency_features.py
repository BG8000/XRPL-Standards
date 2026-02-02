"""
Test Multi-Currency Support and Seller Revenue Charts Features
Tests:
1. GET /api/currencies - returns list of supported currencies (XRP, USD, EUR, BTC)
2. GET /api/currencies/convert/{from}/{to}?amount=X - converts between currencies
3. POST /api/listings with currency field - creates listing with currency info
4. GET /api/seller/dashboard - returns monthly_breakdown for charts
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestCurrencyEndpoints:
    """Test currency-related API endpoints"""
    
    def test_get_currencies_returns_list(self):
        """GET /api/currencies returns list of supported currencies"""
        response = requests.get(f"{BASE_URL}/api/currencies")
        assert response.status_code == 200
        
        data = response.json()
        assert "currencies" in data
        assert "default" in data
        assert data["default"] == "XRP"
        
        currencies = data["currencies"]
        assert len(currencies) == 4  # XRP, USD, EUR, BTC
        
        # Verify all expected currencies are present
        currency_codes = [c["code"] for c in currencies]
        assert "XRP" in currency_codes
        assert "USD" in currency_codes
        assert "EUR" in currency_codes
        assert "BTC" in currency_codes
    
    def test_currencies_have_required_fields(self):
        """Each currency has all required fields"""
        response = requests.get(f"{BASE_URL}/api/currencies")
        assert response.status_code == 200
        
        currencies = response.json()["currencies"]
        required_fields = ["code", "name", "symbol", "decimals", "icon", "is_native", "exchange_rate_to_xrp"]
        
        for currency in currencies:
            for field in required_fields:
                assert field in currency, f"Currency {currency.get('code')} missing field: {field}"
    
    def test_xrp_is_native_currency(self):
        """XRP is marked as native currency with rate 1.0"""
        response = requests.get(f"{BASE_URL}/api/currencies")
        assert response.status_code == 200
        
        currencies = response.json()["currencies"]
        xrp = next((c for c in currencies if c["code"] == "XRP"), None)
        
        assert xrp is not None
        assert xrp["is_native"] == True
        assert xrp["exchange_rate_to_xrp"] == 1.0
        assert xrp["issuer"] is None
    
    def test_usd_exchange_rate(self):
        """USD has correct exchange rate (1 USD = 2.5 XRP)"""
        response = requests.get(f"{BASE_URL}/api/currencies")
        assert response.status_code == 200
        
        currencies = response.json()["currencies"]
        usd = next((c for c in currencies if c["code"] == "USD"), None)
        
        assert usd is not None
        assert usd["exchange_rate_to_xrp"] == 2.5
        assert usd["symbol"] == "$"
        assert usd["is_native"] == False
    
    def test_eur_exchange_rate(self):
        """EUR has correct exchange rate (1 EUR = 2.7 XRP)"""
        response = requests.get(f"{BASE_URL}/api/currencies")
        assert response.status_code == 200
        
        currencies = response.json()["currencies"]
        eur = next((c for c in currencies if c["code"] == "EUR"), None)
        
        assert eur is not None
        assert eur["exchange_rate_to_xrp"] == 2.7
        assert eur["symbol"] == "€"
    
    def test_btc_exchange_rate(self):
        """BTC has correct exchange rate (1 BTC = 150000 XRP)"""
        response = requests.get(f"{BASE_URL}/api/currencies")
        assert response.status_code == 200
        
        currencies = response.json()["currencies"]
        btc = next((c for c in currencies if c["code"] == "BTC"), None)
        
        assert btc is not None
        assert btc["exchange_rate_to_xrp"] == 150000.0
        assert btc["symbol"] == "₿"


class TestCurrencyConversion:
    """Test currency conversion endpoint"""
    
    def test_convert_usd_to_xrp(self):
        """Convert USD to XRP correctly"""
        response = requests.get(f"{BASE_URL}/api/currencies/convert/USD/XRP?amount=100")
        assert response.status_code == 200
        
        data = response.json()
        assert data["from_currency"] == "USD"
        assert data["to_currency"] == "XRP"
        assert data["original_amount"] == 100.0
        assert data["converted_amount"] == 250.0  # 100 * 2.5
        assert data["exchange_rate"] == 2.5
    
    def test_convert_eur_to_xrp(self):
        """Convert EUR to XRP correctly"""
        response = requests.get(f"{BASE_URL}/api/currencies/convert/EUR/XRP?amount=100")
        assert response.status_code == 200
        
        data = response.json()
        assert data["from_currency"] == "EUR"
        assert data["to_currency"] == "XRP"
        assert data["original_amount"] == 100.0
        assert data["converted_amount"] == 270.0  # 100 * 2.7
        assert data["exchange_rate"] == 2.7
    
    def test_convert_btc_to_xrp(self):
        """Convert BTC to XRP correctly"""
        response = requests.get(f"{BASE_URL}/api/currencies/convert/BTC/XRP?amount=1")
        assert response.status_code == 200
        
        data = response.json()
        assert data["from_currency"] == "BTC"
        assert data["to_currency"] == "XRP"
        assert data["original_amount"] == 1.0
        assert data["converted_amount"] == 150000.0  # 1 * 150000
    
    def test_convert_xrp_to_usd(self):
        """Convert XRP to USD correctly"""
        response = requests.get(f"{BASE_URL}/api/currencies/convert/XRP/USD?amount=250")
        assert response.status_code == 200
        
        data = response.json()
        assert data["from_currency"] == "XRP"
        assert data["to_currency"] == "USD"
        assert data["original_amount"] == 250.0
        assert data["converted_amount"] == 100.0  # 250 / 2.5
    
    def test_convert_usd_to_eur(self):
        """Convert USD to EUR correctly"""
        response = requests.get(f"{BASE_URL}/api/currencies/convert/USD/EUR?amount=100")
        assert response.status_code == 200
        
        data = response.json()
        assert data["from_currency"] == "USD"
        assert data["to_currency"] == "EUR"
        # 100 USD = 250 XRP, 250 XRP / 2.7 = 92.59 EUR
        assert abs(data["converted_amount"] - 92.59) < 0.01
    
    def test_convert_invalid_currency_returns_404(self):
        """Invalid currency returns 404"""
        response = requests.get(f"{BASE_URL}/api/currencies/convert/INVALID/XRP?amount=100")
        assert response.status_code == 404
    
    def test_convert_decimal_amounts(self):
        """Conversion works with decimal amounts"""
        response = requests.get(f"{BASE_URL}/api/currencies/convert/USD/XRP?amount=10.50")
        assert response.status_code == 200
        
        data = response.json()
        assert data["original_amount"] == 10.50
        assert data["converted_amount"] == 26.25  # 10.50 * 2.5


class TestListingWithCurrency:
    """Test creating listings with currency field"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        wallet_address = f"rTEST{uuid.uuid4().hex[:20]}"
        response = requests.post(f"{BASE_URL}/api/auth/connect", json={
            "wallet_address": wallet_address,
            "username": f"TEST_currency_user_{uuid.uuid4().hex[:8]}"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Authentication failed")
    
    def test_create_listing_with_usd_currency(self, auth_token):
        """Create listing with USD currency converts to XRP"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        listing_data = {
            "title": f"TEST_USD_Listing_{uuid.uuid4().hex[:8]}",
            "description": "Test listing with USD currency",
            "price_xrp": 0,  # Will be calculated from price_in_currency
            "price_in_currency": 100.0,  # $100
            "currency": "USD",
            "category": "electronics",
            "condition": "new"
        }
        
        response = requests.post(f"{BASE_URL}/api/listings", 
                                 json=listing_data, 
                                 headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert data["currency"] == "USD"
        assert data["price_in_currency"] == 100.0
        assert data["currency_symbol"] == "$"
        assert data["price_xrp"] == 250.0  # 100 * 2.5
    
    def test_create_listing_with_eur_currency(self, auth_token):
        """Create listing with EUR currency converts to XRP"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        listing_data = {
            "title": f"TEST_EUR_Listing_{uuid.uuid4().hex[:8]}",
            "description": "Test listing with EUR currency",
            "price_xrp": 0,
            "price_in_currency": 50.0,  # €50
            "currency": "EUR",
            "category": "fashion",
            "condition": "new"
        }
        
        response = requests.post(f"{BASE_URL}/api/listings", 
                                 json=listing_data, 
                                 headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert data["currency"] == "EUR"
        assert data["price_in_currency"] == 50.0
        assert data["currency_symbol"] == "€"
        assert data["price_xrp"] == 135.0  # 50 * 2.7
    
    def test_create_listing_with_btc_currency(self, auth_token):
        """Create listing with BTC currency converts to XRP"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        listing_data = {
            "title": f"TEST_BTC_Listing_{uuid.uuid4().hex[:8]}",
            "description": "Test listing with BTC currency",
            "price_xrp": 0,
            "price_in_currency": 0.001,  # 0.001 BTC
            "currency": "BTC",
            "category": "collectibles",
            "condition": "new"
        }
        
        response = requests.post(f"{BASE_URL}/api/listings", 
                                 json=listing_data, 
                                 headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert data["currency"] == "BTC"
        assert data["price_in_currency"] == 0.001
        assert data["currency_symbol"] == "₿"
        assert data["price_xrp"] == 150.0  # 0.001 * 150000
    
    def test_create_listing_with_xrp_default(self, auth_token):
        """Create listing with XRP (default) currency"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        listing_data = {
            "title": f"TEST_XRP_Listing_{uuid.uuid4().hex[:8]}",
            "description": "Test listing with XRP currency",
            "price_xrp": 100.0,
            "currency": "XRP",
            "category": "gaming",
            "condition": "new"
        }
        
        response = requests.post(f"{BASE_URL}/api/listings", 
                                 json=listing_data, 
                                 headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert data["currency"] == "XRP"
        assert data["price_xrp"] == 100.0
    
    def test_create_listing_invalid_currency_returns_400(self, auth_token):
        """Create listing with invalid currency returns 400"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        listing_data = {
            "title": f"TEST_Invalid_Currency_{uuid.uuid4().hex[:8]}",
            "description": "Test listing with invalid currency",
            "price_xrp": 100.0,
            "currency": "INVALID",
            "category": "other",
            "condition": "new"
        }
        
        response = requests.post(f"{BASE_URL}/api/listings", 
                                 json=listing_data, 
                                 headers=headers)
        assert response.status_code == 400


class TestSellerDashboardCharts:
    """Test seller dashboard returns data for charts"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        wallet_address = f"rTEST{uuid.uuid4().hex[:20]}"
        response = requests.post(f"{BASE_URL}/api/auth/connect", json={
            "wallet_address": wallet_address,
            "username": f"TEST_chart_user_{uuid.uuid4().hex[:8]}"
        })
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Authentication failed")
    
    def test_dashboard_returns_monthly_breakdown(self, auth_token):
        """Dashboard returns monthly_breakdown for charts"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = requests.get(f"{BASE_URL}/api/seller/dashboard", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "monthly_breakdown" in data
        assert isinstance(data["monthly_breakdown"], list)
    
    def test_monthly_breakdown_has_chart_fields(self, auth_token):
        """Monthly breakdown has fields needed for charts"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = requests.get(f"{BASE_URL}/api/seller/dashboard", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        # Even if empty, structure should be correct
        # If there's data, verify fields
        if data["monthly_breakdown"]:
            month_data = data["monthly_breakdown"][0]
            assert "month" in month_data
            assert "revenue_xrp" in month_data
            assert "fees_xrp" in month_data
            assert "net_xrp" in month_data
            assert "orders" in month_data
    
    def test_dashboard_summary_has_chart_data(self, auth_token):
        """Dashboard summary has data for stats cards"""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = requests.get(f"{BASE_URL}/api/seller/dashboard", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        summary = data["summary"]
        
        # These fields are used for stats cards
        assert "total_revenue_xrp" in summary
        assert "net_earnings_xrp" in summary
        assert "total_fees_paid_xrp" in summary
        assert "total_orders" in summary
        assert "completed_orders" in summary
        assert "pending_orders" in summary


class TestGetCurrencyInfo:
    """Test getting individual currency info"""
    
    def test_get_xrp_info(self):
        """Get XRP currency info"""
        response = requests.get(f"{BASE_URL}/api/currencies/XRP")
        assert response.status_code == 200
        
        data = response.json()
        assert data["code"] == "XRP"
        assert data["is_native"] == True
    
    def test_get_usd_info(self):
        """Get USD currency info"""
        response = requests.get(f"{BASE_URL}/api/currencies/USD")
        assert response.status_code == 200
        
        data = response.json()
        assert data["code"] == "USD"
        assert data["symbol"] == "$"
        assert data["issuer"] is not None  # Bitstamp issuer
    
    def test_get_invalid_currency_returns_404(self):
        """Get invalid currency returns 404"""
        response = requests.get(f"{BASE_URL}/api/currencies/INVALID")
        assert response.status_code == 404


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
