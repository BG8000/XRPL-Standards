"""
Test Migration Endpoints: fix-ownership and fix-urls
Tests P0 bug fix for 'My Services' page appearing empty after database migration.

The fix-ownership endpoint auto-detects the correct admin user (cyberforexblockchain@gmail.com)
and assigns all services to them. The fix-urls endpoint updates service URLs to use PUBLIC_URL.
"""
import pytest
import requests
import os

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")


class TestHealthCheck:
    """Health check endpoint tests"""
    
    def test_health_check_returns_healthy(self):
        """GET /api/health - health check returns healthy status"""
        response = requests.get(f"{BASE_URL}/api/health", allow_redirects=True)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "2.0.0"
        assert data["architecture"] == "modular"
        print("✓ Health check passed")


class TestFixOwnership:
    """Test fix-ownership migration endpoint"""
    
    def test_fix_ownership_auto_detect_admin(self):
        """POST /api/admin/fix-ownership - auto-detects correct admin user"""
        response = requests.post(f"{BASE_URL}/api/admin/fix-ownership", allow_redirects=True)
        assert response.status_code == 200
        data = response.json()
        
        # Verify success
        assert data["success"] == True
        # Verify correct admin email detected
        assert data["owner_email"] == "cyberforexblockchain@gmail.com"
        assert data["owner_id"] == "user_79e395121b15"
        # Verify all services assigned
        assert data["total_owned_services"] == 30
        assert data["admin_set"] == True
        print(f"✓ fix-ownership auto-detected admin: {data['owner_email']}")
        print(f"  - Services owned: {data['total_owned_services']}")
    
    def test_fix_ownership_explicit_email(self):
        """POST /api/admin/fix-ownership?email=cyberforexblockchain@gmail.com - explicit email works"""
        response = requests.post(
            f"{BASE_URL}/api/admin/fix-ownership?email=cyberforexblockchain@gmail.com",
            allow_redirects=True
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] == True
        assert data["owner_email"] == "cyberforexblockchain@gmail.com"
        assert data["owner_id"] == "user_79e395121b15"
        assert data["total_owned_services"] == 30
        print(f"✓ fix-ownership explicit email works: {data['owner_email']}")


class TestFixUrls:
    """Test fix-urls migration endpoint"""
    
    def test_fix_urls_updates_all_services(self):
        """POST /api/admin/fix-urls - fixes stale URLs to use PUBLIC_URL"""
        response = requests.post(f"{BASE_URL}/api/admin/fix-urls", allow_redirects=True)
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] == True
        assert "public_url" in data
        assert data["total_services"] == 30
        # Message confirms URLs updated
        assert "production domain" in data["message"].lower() or "updated" in data["message"].lower()
        print(f"✓ fix-urls updated services to: {data['public_url']}")
        print(f"  - Total services: {data['total_services']}")


class TestPublicServicesListing:
    """Test public services listing"""
    
    def test_services_listing_returns_all_services(self):
        """GET /api/services - public service listing returns services"""
        response = requests.get(f"{BASE_URL}/api/services", allow_redirects=True)
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) == 30
        
        # Verify first service has expected fields
        if data:
            service = data[0]
            assert "service_id" in service
            assert "name" in service
            assert "provider_id" in service
            # All should be owned by admin
            assert service["provider_id"] == "user_79e395121b15"
        
        print(f"✓ Public services listing returned {len(data)} services")


class TestAuthenticatedEndpoints:
    """Test auth-protected endpoints"""
    
    @pytest.fixture
    def admin_session_token(self):
        """Create a session for the admin user"""
        import subprocess
        result = subprocess.run([
            "mongosh", "--quiet", "--eval",
            """
            use('test_database');
            var userId = 'user_79e395121b15';
            var sessionToken = 'pytest_admin_session_' + Date.now();
            db.user_sessions.deleteMany({user_id: userId, session_token: {$regex: '^pytest_admin_session_'}});
            db.user_sessions.insertOne({
              user_id: userId,
              session_token: sessionToken,
              expires_at: new Date(Date.now() + 7*24*60*60*1000),
              created_at: new Date()
            });
            print(sessionToken);
            """
        ], capture_output=True, text=True)
        token = result.stdout.strip()
        return token
    
    def test_my_services_returns_all_for_admin(self, admin_session_token):
        """GET /api/services/my - returns all 30 services when authenticated as admin"""
        response = requests.get(
            f"{BASE_URL}/api/services/my",
            headers={"Authorization": f"Bearer {admin_session_token}"},
            allow_redirects=True
        )
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) == 30
        print(f"✓ My Services returned {len(data)} services for admin user")
    
    def test_anp_readiness_dashboard_for_admin(self, admin_session_token):
        """GET /api/anp/readiness/dashboard - returns ANP readiness data when authenticated as admin"""
        response = requests.get(
            f"{BASE_URL}/api/anp/readiness/dashboard",
            headers={"Authorization": f"Bearer {admin_session_token}"},
            allow_redirects=True
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "provider_id" in data
        assert data["provider_id"] == "user_79e395121b15"
        assert "summary" in data
        assert data["summary"]["total_services"] == 30
        assert "services" in data
        assert len(data["services"]) == 30
        print(f"✓ ANP Readiness Dashboard returned data for {data['summary']['total_services']} services")
    
    def test_auth_me_returns_admin_user(self, admin_session_token):
        """GET /api/auth/me - returns admin user data"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {admin_session_token}"},
            allow_redirects=True
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["user_id"] == "user_79e395121b15"
        assert data["email"] == "cyberforexblockchain@gmail.com"
        assert data["role"] == "admin"
        print(f"✓ Auth me returned admin user: {data['email']}")


class TestServicesMyEndpointLogic:
    """Test the logic of /services/my endpoint specifically"""
    
    @pytest.fixture
    def admin_session_token(self):
        """Create a session for the admin user"""
        import subprocess
        result = subprocess.run([
            "mongosh", "--quiet", "--eval",
            """
            use('test_database');
            var userId = 'user_79e395121b15';
            var sessionToken = 'pytest_admin_session_' + Date.now();
            db.user_sessions.deleteMany({user_id: userId, session_token: {$regex: '^pytest_admin_session_'}});
            db.user_sessions.insertOne({
              user_id: userId,
              session_token: sessionToken,
              expires_at: new Date(Date.now() + 7*24*60*60*1000),
              created_at: new Date()
            });
            print(sessionToken);
            """
        ], capture_output=True, text=True)
        token = result.stdout.strip()
        return token
    
    def test_admin_sees_all_services(self, admin_session_token):
        """Admin user should see all services due to admin check in /services/my"""
        response = requests.get(
            f"{BASE_URL}/api/services/my",
            headers={"Authorization": f"Bearer {admin_session_token}"},
            allow_redirects=True
        )
        data = response.json()
        
        # All services should be visible to admin
        assert len(data) == 30
        
        # Verify service structure
        for service in data[:3]:
            assert "service_id" in service
            assert "name" in service
            assert "provider_id" in service
            assert "status" in service
        
        print(f"✓ Admin sees all 30 services in My Services")
    
    def test_unauthenticated_returns_401(self):
        """Unauthenticated request to /services/my should return 401"""
        response = requests.get(f"{BASE_URL}/api/services/my", allow_redirects=True)
        assert response.status_code == 401
        print("✓ Unauthenticated request correctly returns 401")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
