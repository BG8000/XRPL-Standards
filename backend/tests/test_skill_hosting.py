"""
Test Skill Hosting as a Service — Third-party AI service providers can register their SKILL.md on NEXUS registry.

NEXUS becomes both a skill publisher (30 native services) and a skill tracker/registry.

Tests cover:
- POST /api/skills/register - Register a new third-party skill
- GET /api/skills/hosted - List hosted skills with status filtering
- GET /api/skills/hosted/{skill_id} - Get skill metadata, discovery_count increment
- GET /api/skills/hosted/{skill_id}/raw - Get raw SKILL.md in markdown
- PUT /api/skills/hosted/{skill_id} - Update skill with api_key
- DELETE /api/skills/hosted/{skill_id} - Remove skill with api_key
- POST /api/skills/hosted/{skill_id}/verify - Admin approve/reject skill
- GET /api/skills - Unified listing (NEXUS + hosted)
- GET /api/skills/search - Search with source filter (nexus, hosted)
- GET /api/skills/stats - Registry statistics
"""

import pytest
import requests
import os
import uuid

# Backend URL from environment
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestSkillRegistration:
    """Test POST /api/skills/register endpoint"""

    @pytest.fixture(scope="class")
    def test_skill_data(self):
        """Test skill data for registration"""
        unique_id = uuid.uuid4().hex[:8]
        return {
            "name": f"TEST_Blockchain Data Agent {unique_id}",
            "description": "A test AI agent that provides blockchain data analysis and on-chain intelligence for Cardano network.",
            "tags": ["blockchain", "defi", "cardano", "analytics", "test"],
            "input_types": ["text", "data"],
            "input_schema": {
                "query": "The blockchain data query or address to analyze",
                "chain": "Blockchain network (default: cardano)",
                "timeframe": "Time range for analysis (e.g., 24h, 7d, 30d)"
            },
            "invoke_url": "https://example.com/api/blockchain-agent",  # External URL
            "price": 0.50,
            "price_currency": "USDC",
            "provider": {
                "name": "TEST Provider Inc",
                "url": "https://testprovider.example.com",
                "wallet_address": "addr1qxtest123456789",
                "contact": "test@testprovider.example.com"
            }
        }

    def test_register_skill_success(self, test_skill_data):
        """Test successful skill registration returns skill_id, slug, api_key"""
        response = requests.post(f"{BASE_URL}/api/skills/register", json=test_skill_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("success") is True
        assert "skill_id" in data, "Response should contain skill_id"
        assert "slug" in data, "Response should contain slug"
        assert "api_key" in data, "Response should contain api_key"
        assert "status" in data, "Response should contain status"
        assert data["skill_id"].startswith("ext_"), "skill_id should start with 'ext_'"
        assert "skill_url" in data, "Response should contain skill_url"
        assert "skill_json" in data, "Response should contain skill_json"
        assert "management" in data, "Response should contain management instructions"
        
        # Store for cleanup
        self.__class__.registered_skill_id = data["skill_id"]
        self.__class__.registered_api_key = data["api_key"]
        self.__class__.registered_slug = data["slug"]
        
        print(f"✓ Registered skill: {data['skill_id']} with slug: {data['slug']}")

    def test_register_skill_invalid_empty_name(self):
        """Test registration with empty name returns 400"""
        invalid_data = {
            "name": "",  # Empty name
            "description": "A test skill description that is valid",
            "tags": ["test"],
            "input_schema": {"query": "input"},
            "invoke_url": "https://example.com/api/test",
            "price": 0.10,
            "provider": {"name": "Test"}
        }
        response = requests.post(f"{BASE_URL}/api/skills/register", json=invalid_data)
        assert response.status_code == 422, f"Expected 422 for validation error, got {response.status_code}"
        print("✓ Empty name correctly rejected with 422")

    def test_register_skill_invalid_invoke_url(self):
        """Test registration with invalid invoke_url (not http) returns 400"""
        invalid_data = {
            "name": "TEST_Invalid URL Skill",
            "description": "A test skill with invalid URL",
            "tags": ["test"],
            "input_schema": {"query": "input"},
            "invoke_url": "ftp://example.com/api/test",  # Invalid protocol
            "price": 0.10,
            "provider": {"name": "Test"}
        }
        response = requests.post(f"{BASE_URL}/api/skills/register", json=invalid_data)
        assert response.status_code == 400, f"Expected 400 for invalid URL, got {response.status_code}"
        
        data = response.json()
        assert "detail" in data, "Response should contain detail"
        print("✓ Invalid invoke_url correctly rejected with 400")


class TestHostedSkillsListing:
    """Test GET /api/skills/hosted endpoint"""

    def test_list_hosted_skills_default_active(self):
        """Test listing hosted skills (default: active only)"""
        response = requests.get(f"{BASE_URL}/api/skills/hosted")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "total" in data, "Response should contain total"
        assert "skills" in data, "Response should contain skills array"
        assert isinstance(data["skills"], list), "skills should be a list"
        
        # Check all returned skills are active
        for skill in data["skills"]:
            assert skill.get("status") == "active", f"Default listing should only show active skills, got {skill.get('status')}"
            assert "skill_id" in skill
            assert "name" in skill
            assert "source" in skill and skill["source"] == "hosted"
        
        print(f"✓ Listed {data['total']} active hosted skills")

    def test_list_hosted_skills_all_status(self):
        """Test listing all hosted skills (status=all)"""
        response = requests.get(f"{BASE_URL}/api/skills/hosted?status=all")
        assert response.status_code == 200
        
        data = response.json()
        assert "total" in data
        assert "skills" in data
        print(f"✓ Listed {data['total']} total hosted skills (all statuses)")

    def test_list_hosted_skills_pending_status(self):
        """Test listing pending hosted skills"""
        response = requests.get(f"{BASE_URL}/api/skills/hosted?status=pending")
        assert response.status_code == 200
        
        data = response.json()
        assert "total" in data
        # All returned skills should be pending
        for skill in data["skills"]:
            assert skill.get("status") == "pending", f"Expected pending skills, got {skill.get('status')}"
        print(f"✓ Listed {data['total']} pending hosted skills")


class TestHostedSkillRetrieval:
    """Test GET /api/skills/hosted/{skill_id} and /raw endpoints"""

    @pytest.fixture(scope="class")
    def existing_hosted_skill(self):
        """Get an existing hosted skill for testing"""
        response = requests.get(f"{BASE_URL}/api/skills/hosted?status=all")
        if response.status_code == 200:
            data = response.json()
            if data.get("skills"):
                return data["skills"][0]
        return None

    def test_get_hosted_skill_metadata(self, existing_hosted_skill):
        """Test getting hosted skill metadata returns proper structure and increments discovery_count"""
        if existing_hosted_skill is None:
            pytest.skip("No hosted skills available for testing")
        
        skill_id = existing_hosted_skill["skill_id"]
        
        # Fetch skill first time
        response1 = requests.get(f"{BASE_URL}/api/skills/hosted/{skill_id}")
        assert response1.status_code == 200, f"Expected 200, got {response1.status_code}"
        
        data = response1.json()
        assert "skill_id" in data
        assert "name" in data
        assert "description" in data
        assert "tags" in data
        assert "invoke_url" in data
        assert "provider" in data
        assert "status" in data
        assert "source" in data and data["source"] == "hosted"
        
        # Get count from first request (note: increment happens after fetch, so this shows pre-increment)
        count_after_first = data.get("stats", {}).get("discovery_count", 0)
        
        # Fetch skill second time - this should return count that includes the first request's increment
        response2 = requests.get(f"{BASE_URL}/api/skills/hosted/{skill_id}")
        assert response2.status_code == 200
        count_after_second = response2.json().get("stats", {}).get("discovery_count", 0)
        
        # The second request should show count incremented by 1 (from first request)
        assert count_after_second == count_after_first + 1, f"discovery_count should increment: {count_after_first} -> {count_after_second}"
        
        print(f"✓ Retrieved hosted skill {skill_id}, discovery_count: {count_after_first} -> {count_after_second}")

    def test_get_hosted_skill_nonexistent(self):
        """Test getting nonexistent hosted skill returns 404"""
        response = requests.get(f"{BASE_URL}/api/skills/hosted/nonexistent_skill_id_12345")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Nonexistent hosted skill correctly returns 404")

    def test_get_hosted_skill_raw_markdown(self, existing_hosted_skill):
        """Test getting raw SKILL.md returns text/markdown"""
        if existing_hosted_skill is None:
            pytest.skip("No hosted skills available for testing")
        
        skill_id = existing_hosted_skill["skill_id"]
        response = requests.get(f"{BASE_URL}/api/skills/hosted/{skill_id}/raw")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert "text/markdown" in response.headers.get("content-type", ""), "Content-Type should be text/markdown"
        
        content = response.text
        # Verify SKILL.md has YAML frontmatter
        assert content.startswith("---"), "SKILL.md should start with YAML frontmatter"
        assert "skill:" in content, "SKILL.md should have skill field"
        assert "name:" in content, "SKILL.md should have name field"
        assert "endpoints:" in content, "SKILL.md should have endpoints section"
        assert "payment:" in content, "SKILL.md should have payment section"
        assert "trust:" in content, "SKILL.md should have trust section"
        
        print(f"✓ Retrieved raw SKILL.md for {skill_id}, content-type: text/markdown")


class TestHostedSkillUpdate:
    """Test PUT /api/skills/hosted/{skill_id} endpoint"""

    @pytest.fixture(scope="class")
    def registered_skill(self):
        """Register a test skill to update"""
        unique_id = uuid.uuid4().hex[:8]
        skill_data = {
            "name": f"TEST_Update Test Skill {unique_id}",
            "description": "A skill for testing update functionality with api_key authentication.",
            "tags": ["test", "update"],
            "input_schema": {"input": "test input"},
            "invoke_url": "https://example.com/api/update-test",
            "price": 0.25,
            "provider": {"name": "TEST Update Provider"}
        }
        response = requests.post(f"{BASE_URL}/api/skills/register", json=skill_data)
        if response.status_code == 200:
            return response.json()
        return None

    def test_update_skill_with_correct_api_key(self, registered_skill):
        """Test updating skill with correct api_key succeeds"""
        if registered_skill is None:
            pytest.skip("Could not register test skill")
        
        skill_id = registered_skill["skill_id"]
        api_key = registered_skill["api_key"]
        
        update_data = {
            "api_key": api_key,
            "description": "Updated description for testing purposes.",
            "price": 0.35
        }
        
        response = requests.put(f"{BASE_URL}/api/skills/hosted/{skill_id}", json=update_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("success") is True
        assert "updated_fields" in data
        assert "description" in data["updated_fields"]
        assert "price" in data["updated_fields"]
        
        print(f"✓ Updated skill {skill_id} with correct api_key")

    def test_update_skill_with_wrong_api_key(self, registered_skill):
        """Test updating skill with wrong api_key returns 403"""
        if registered_skill is None:
            pytest.skip("Could not register test skill")
        
        skill_id = registered_skill["skill_id"]
        
        update_data = {
            "api_key": "wrong_api_key_12345",
            "description": "This update should fail"
        }
        
        response = requests.put(f"{BASE_URL}/api/skills/hosted/{skill_id}", json=update_data)
        assert response.status_code == 403, f"Expected 403 for wrong api_key, got {response.status_code}"
        print("✓ Update with wrong api_key correctly rejected with 403")


class TestHostedSkillVerification:
    """Test POST /api/skills/hosted/{skill_id}/verify endpoint"""

    @pytest.fixture(scope="class")
    def skill_to_verify(self):
        """Register a skill for verification testing"""
        unique_id = uuid.uuid4().hex[:8]
        skill_data = {
            "name": f"TEST_Verify Test Skill {unique_id}",
            "description": "A skill for testing admin verification functionality.",
            "tags": ["test", "verify"],
            "input_schema": {"input": "test"},
            "invoke_url": "https://unreachable-url-test.example.com/api",  # Unreachable URL = pending
            "price": 0.15,
            "provider": {"name": "TEST Verify Provider"}
        }
        response = requests.post(f"{BASE_URL}/api/skills/register", json=skill_data)
        if response.status_code == 200:
            return response.json()
        return None

    def test_verify_skill_approve(self, skill_to_verify):
        """Test admin approve action changes status to active"""
        if skill_to_verify is None:
            pytest.skip("Could not register test skill for verification")
        
        skill_id = skill_to_verify["skill_id"]
        
        verify_data = {"action": "approve", "reason": "Approved for testing"}
        response = requests.post(f"{BASE_URL}/api/skills/hosted/{skill_id}/verify", json=verify_data)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("success") is True
        assert data.get("status") == "active"
        assert data.get("action") == "approve"
        
        print(f"✓ Admin approved skill {skill_id}, status -> active")

    def test_verify_skill_reject(self):
        """Test admin reject action changes status to rejected"""
        # Register a new skill for rejection
        unique_id = uuid.uuid4().hex[:8]
        skill_data = {
            "name": f"TEST_Reject Test Skill {unique_id}",
            "description": "A skill for testing rejection functionality.",
            "tags": ["test", "reject"],
            "input_schema": {"input": "test"},
            "invoke_url": "https://example.com/api/reject-test",
            "price": 0.10,
            "provider": {"name": "TEST Reject Provider"}
        }
        
        reg_response = requests.post(f"{BASE_URL}/api/skills/register", json=skill_data)
        if reg_response.status_code != 200:
            pytest.skip("Could not register skill for rejection test")
        
        skill_id = reg_response.json()["skill_id"]
        
        verify_data = {"action": "reject", "reason": "Rejected for testing purposes"}
        response = requests.post(f"{BASE_URL}/api/skills/hosted/{skill_id}/verify", json=verify_data)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("success") is True
        assert data.get("status") == "rejected"
        assert data.get("action") == "reject"
        
        print(f"✓ Admin rejected skill {skill_id}, status -> rejected")


class TestHostedSkillDeletion:
    """Test DELETE /api/skills/hosted/{skill_id} endpoint"""

    def test_delete_skill_with_correct_api_key(self):
        """Test deleting skill with correct api_key succeeds"""
        # Register a skill to delete
        unique_id = uuid.uuid4().hex[:8]
        skill_data = {
            "name": f"TEST_Delete Test Skill {unique_id}",
            "description": "A skill for testing deletion functionality.",
            "tags": ["test", "delete"],
            "input_schema": {"input": "test"},
            "invoke_url": "https://example.com/api/delete-test",
            "price": 0.05,
            "provider": {"name": "TEST Delete Provider"}
        }
        
        reg_response = requests.post(f"{BASE_URL}/api/skills/register", json=skill_data)
        assert reg_response.status_code == 200, f"Failed to register skill for deletion test"
        
        skill_id = reg_response.json()["skill_id"]
        api_key = reg_response.json()["api_key"]
        
        # Delete with correct api_key (sent in body)
        delete_response = requests.delete(
            f"{BASE_URL}/api/skills/hosted/{skill_id}",
            json={"api_key": api_key}
        )
        
        assert delete_response.status_code == 200, f"Expected 200, got {delete_response.status_code}: {delete_response.text}"
        
        data = delete_response.json()
        assert data.get("success") is True
        
        # Verify skill no longer exists
        get_response = requests.get(f"{BASE_URL}/api/skills/hosted/{skill_id}")
        assert get_response.status_code == 404, "Deleted skill should return 404"
        
        print(f"✓ Deleted skill {skill_id} with correct api_key")

    def test_delete_skill_with_wrong_api_key(self):
        """Test deleting skill with wrong api_key returns 403"""
        # Register a skill to attempt deletion
        unique_id = uuid.uuid4().hex[:8]
        skill_data = {
            "name": f"TEST_Delete Fail Skill {unique_id}",
            "description": "A skill for testing failed deletion.",
            "tags": ["test"],
            "input_schema": {"input": "test"},
            "invoke_url": "https://example.com/api/delete-fail",
            "price": 0.05,
            "provider": {"name": "TEST Provider"}
        }
        
        reg_response = requests.post(f"{BASE_URL}/api/skills/register", json=skill_data)
        if reg_response.status_code != 200:
            pytest.skip("Could not register skill for deletion test")
        
        skill_id = reg_response.json()["skill_id"]
        
        # Attempt delete with wrong api_key
        delete_response = requests.delete(
            f"{BASE_URL}/api/skills/hosted/{skill_id}",
            json={"api_key": "wrong_api_key_xyz"}
        )
        
        assert delete_response.status_code == 403, f"Expected 403, got {delete_response.status_code}"
        print("✓ Delete with wrong api_key correctly rejected with 403")


class TestUnifiedSkillsListing:
    """Test GET /api/skills endpoint includes both NEXUS and hosted skills"""

    def test_skills_includes_nexus_and_hosted(self):
        """Test /api/skills lists both NEXUS native and hosted third-party skills"""
        response = requests.get(f"{BASE_URL}/api/skills")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_skills" in data, "Response should have total_skills"
        assert "nexus_skills" in data, "Response should have nexus_skills count"
        assert "hosted_skills" in data, "Response should have hosted_skills count"
        assert "skills" in data, "Response should have skills array"
        
        # Verify NEXUS skills present (should be 30)
        nexus_skills = [s for s in data["skills"] if s.get("source") == "nexus"]
        hosted_skills = [s for s in data["skills"] if s.get("source") == "hosted"]
        
        assert len(nexus_skills) == 30, f"Expected 30 NEXUS skills, got {len(nexus_skills)}"
        assert data["nexus_skills"] == 30, "nexus_skills count should be 30"
        
        # Total should equal nexus + hosted
        expected_total = data["nexus_skills"] + data["hosted_skills"]
        assert data["total_skills"] == expected_total, f"total_skills ({data['total_skills']}) should equal nexus ({data['nexus_skills']}) + hosted ({data['hosted_skills']})"
        
        print(f"✓ Unified skills listing: {data['nexus_skills']} NEXUS + {data['hosted_skills']} hosted = {data['total_skills']} total")


class TestSkillsSearch:
    """Test GET /api/skills/search endpoint with source filtering"""

    def test_search_hosted_only(self):
        """Test search with source=hosted returns only hosted skills"""
        response = requests.get(f"{BASE_URL}/api/skills/search?source=hosted")
        assert response.status_code == 200
        
        data = response.json()
        assert "skills" in data
        
        # All results should be from hosted source
        for skill in data["skills"]:
            assert skill.get("source") == "hosted", f"Expected hosted source, got {skill.get('source')}"
        
        print(f"✓ Search source=hosted returns {data['total']} hosted skills only")

    def test_search_nexus_only(self):
        """Test search with source=nexus returns only NEXUS skills"""
        response = requests.get(f"{BASE_URL}/api/skills/search?source=nexus")
        assert response.status_code == 200
        
        data = response.json()
        assert "skills" in data
        
        # All results should be from nexus source
        for skill in data["skills"]:
            assert skill.get("source") == "nexus", f"Expected nexus source, got {skill.get('source')}"
        
        assert data["total"] == 30, f"Expected 30 NEXUS skills, got {data['total']}"
        print(f"✓ Search source=nexus returns {data['total']} NEXUS skills only")

    def test_search_by_tag_defi(self):
        """Test search by tag=defi returns DeFi skills"""
        response = requests.get(f"{BASE_URL}/api/skills/search?tag=defi")
        assert response.status_code == 200
        
        data = response.json()
        # All results should have defi tag
        for skill in data["skills"]:
            tags_lower = [t.lower() for t in skill.get("tags", [])]
            assert any("defi" in t for t in tags_lower), f"Skill should have defi tag, has: {skill.get('tags')}"
        
        print(f"✓ Search tag=defi returns {data['total']} skills")

    def test_search_by_query_weather(self):
        """Test search by q=weather finds Weather Oracle Agent (if exists)"""
        response = requests.get(f"{BASE_URL}/api/skills/search?q=weather")
        assert response.status_code == 200
        
        data = response.json()
        print(f"✓ Search q=weather returns {data['total']} results")


class TestSkillsStats:
    """Test GET /api/skills/stats endpoint"""

    def test_stats_returns_correct_counts(self):
        """Test stats endpoint returns nexus_skills, hosted_skills counts"""
        response = requests.get(f"{BASE_URL}/api/skills/stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "registry" in data
        assert "nexus_skills" in data
        assert "hosted_skills" in data
        assert "total_skills" in data
        
        # Verify hosted_skills has breakdown
        hosted = data["hosted_skills"]
        assert "total" in hosted
        assert "active" in hosted
        assert "pending" in hosted
        
        # Verify total_skills = nexus + hosted_active
        expected_total = data["nexus_skills"] + hosted["active"]
        assert data["total_skills"] == expected_total, f"total_skills should be nexus + active_hosted"
        
        print(f"✓ Stats: nexus={data['nexus_skills']}, hosted_total={hosted['total']}, hosted_active={hosted['active']}, total={data['total_skills']}")


class TestSkillMdFormat:
    """Test SKILL.md has proper YAML frontmatter with required sections"""

    def test_hosted_skill_md_has_yaml_frontmatter(self):
        """Verify hosted skill SKILL.md has proper YAML frontmatter"""
        # Get a hosted skill
        response = requests.get(f"{BASE_URL}/api/skills/hosted?status=active&limit=1")
        if response.status_code != 200 or not response.json().get("skills"):
            pytest.skip("No active hosted skills to test")
        
        skill = response.json()["skills"][0]
        skill_id = skill["skill_id"]
        
        # Get raw SKILL.md
        raw_response = requests.get(f"{BASE_URL}/api/skills/hosted/{skill_id}/raw")
        assert raw_response.status_code == 200
        
        content = raw_response.text
        
        # Verify YAML frontmatter structure
        assert content.startswith("---"), "SKILL.md should start with ---"
        assert "skill:" in content, "Should have skill field"
        assert "name:" in content, "Should have name field"
        assert "description:" in content, "Should have description field"
        assert "author:" in content, "Should have author (provider) field"
        assert "price:" in content, "Should have price field"
        assert "tags:" in content, "Should have tags field"
        assert "payment:" in content, "Should have payment section"
        assert "endpoints:" in content, "Should have endpoints section"
        assert "trust:" in content, "Should have trust section"
        
        print("✓ Hosted skill SKILL.md has proper YAML frontmatter with all required sections")


# Cleanup fixtures
@pytest.fixture(scope="session", autouse=True)
def cleanup_test_skills():
    """Cleanup TEST_ prefixed skills after all tests complete"""
    yield
    # Note: We don't have a bulk cleanup endpoint, so test skills with TEST_ prefix remain
    # They can be manually cleaned or the test suite creates unique skills each run
    print("Test cleanup: TEST_ prefixed skills may remain in database")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
