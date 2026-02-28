"""
SKILL.md Registry Tests — Testing NEXUS as a skill publisher and registry/tracker.

Tests cover:
- GET /api/well-known/skill.md - Master SKILL.md in markdown with YAML frontmatter
- GET /api/skills - Registry listing all 30 skills
- GET /api/skills/{slug} - Structured JSON for individual skills
- GET /api/skills/{slug}/raw - Raw markdown SKILL.md
- GET /api/skills/search - Semantic skill search with q, tag, max_price, input_type
- 404 handling for nonexistent skills
"""

import pytest
import requests
import os
import re

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestMasterSkillMd:
    """Tests for the master SKILL.md at /api/well-known/skill.md"""
    
    def test_master_skill_md_returns_200(self):
        """GET /api/well-known/skill.md should return 200"""
        response = requests.get(f"{BASE_URL}/api/well-known/skill.md")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: GET /api/well-known/skill.md returns 200")
    
    def test_master_skill_md_content_type_is_markdown(self):
        """GET /api/well-known/skill.md should return text/markdown"""
        response = requests.get(f"{BASE_URL}/api/well-known/skill.md")
        content_type = response.headers.get('content-type', '')
        assert 'text/markdown' in content_type or 'text/plain' in content_type, f"Expected markdown, got {content_type}"
        print(f"PASS: Content-Type is {content_type}")
    
    def test_master_skill_md_has_yaml_frontmatter(self):
        """Master SKILL.md should contain YAML frontmatter with required fields"""
        response = requests.get(f"{BASE_URL}/api/well-known/skill.md")
        content = response.text
        
        # Check for YAML frontmatter delimiters
        assert content.startswith('---'), "SKILL.md should start with '---' for YAML frontmatter"
        
        # Find the closing --- for frontmatter
        frontmatter_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
        assert frontmatter_match, "SKILL.md should have valid YAML frontmatter block"
        
        frontmatter = frontmatter_match.group(1)
        
        # Check required fields in frontmatter
        required_fields = ['skill:', 'version:', 'name:', 'protocols:', 'payment:', 'services:']
        for field in required_fields:
            assert field in frontmatter, f"YAML frontmatter missing required field: {field}"
        
        print(f"PASS: YAML frontmatter contains required fields: {required_fields}")
    
    def test_master_skill_md_lists_all_30_services(self):
        """Master SKILL.md should list all 30 services"""
        response = requests.get(f"{BASE_URL}/api/well-known/skill.md")
        content = response.text
        
        # Count services in YAML frontmatter (each starts with "  - slug:")
        service_count = content.count('  - slug:')
        assert service_count == 30, f"Expected 30 services in YAML, got {service_count}"
        print(f"PASS: Master SKILL.md lists {service_count} services")


class TestSkillsRegistry:
    """Tests for GET /api/skills - the registry listing endpoint"""
    
    def test_skills_registry_returns_200(self):
        """GET /api/skills should return 200"""
        response = requests.get(f"{BASE_URL}/api/skills")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: GET /api/skills returns 200")
    
    def test_skills_registry_returns_json(self):
        """GET /api/skills should return valid JSON"""
        response = requests.get(f"{BASE_URL}/api/skills")
        data = response.json()
        assert isinstance(data, dict), "Response should be a JSON object"
        print("PASS: GET /api/skills returns valid JSON")
    
    def test_skills_registry_total_equals_30(self):
        """GET /api/skills should have total_skills = 30"""
        response = requests.get(f"{BASE_URL}/api/skills")
        data = response.json()
        assert data.get('total_skills') == 30, f"Expected total_skills=30, got {data.get('total_skills')}"
        print(f"PASS: total_skills = {data.get('total_skills')}")
    
    def test_skills_registry_has_required_structure(self):
        """GET /api/skills should have schema_version, registry, skills, payment, discovery"""
        response = requests.get(f"{BASE_URL}/api/skills")
        data = response.json()
        
        required_keys = ['schema_version', 'registry', 'total_skills', 'skills', 'payment', 'discovery']
        for key in required_keys:
            assert key in data, f"Response missing required key: {key}"
        
        print(f"PASS: Registry has all required keys: {required_keys}")
    
    def test_all_30_skills_have_valid_urls(self):
        """All 30 skills should have skill_url, invoke_url, agent_card_url"""
        response = requests.get(f"{BASE_URL}/api/skills")
        data = response.json()
        skills = data.get('skills', [])
        
        assert len(skills) == 30, f"Expected 30 skills, got {len(skills)}"
        
        for skill in skills:
            assert 'skill_url' in skill, f"Skill {skill.get('slug')} missing skill_url"
            assert 'invoke_url' in skill, f"Skill {skill.get('slug')} missing invoke_url"
            assert 'agent_card_url' in skill, f"Skill {skill.get('slug')} missing agent_card_url"
            
            # Verify URLs are properly formatted
            assert skill['skill_url'].startswith('http'), f"skill_url should start with http: {skill['skill_url']}"
            assert skill['invoke_url'].startswith('http'), f"invoke_url should start with http: {skill['invoke_url']}"
            assert skill['agent_card_url'].startswith('http'), f"agent_card_url should start with http: {skill['agent_card_url']}"
        
        print(f"PASS: All 30 skills have valid skill_url, invoke_url, and agent_card_url")


class TestIndividualSkillJSON:
    """Tests for GET /api/skills/{slug} - individual skill JSON"""
    
    def test_research_skill_json_returns_200(self):
        """GET /api/skills/research should return 200"""
        response = requests.get(f"{BASE_URL}/api/skills/research")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: GET /api/skills/research returns 200")
    
    def test_research_skill_json_structure(self):
        """GET /api/skills/research should return structured JSON with required fields"""
        response = requests.get(f"{BASE_URL}/api/skills/research")
        data = response.json()
        
        required_fields = ['skill', 'version', 'name', 'description', 'price', 'tags', 
                          'input_types', 'input_schema', 'protocols', 'endpoints', 'payment', 'example_request']
        for field in required_fields:
            assert field in data, f"Research skill JSON missing field: {field}"
        
        # Verify endpoints structure
        assert 'invoke' in data['endpoints'], "endpoints missing 'invoke'"
        assert 'agent_card' in data['endpoints'], "endpoints missing 'agent_card'"
        assert 'skill_raw' in data['endpoints'], "endpoints missing 'skill_raw'"
        
        print(f"PASS: Research skill JSON has all required fields and endpoints")
    
    def test_nonexistent_skill_json_returns_404(self):
        """GET /api/skills/nonexistent should return 404"""
        response = requests.get(f"{BASE_URL}/api/skills/nonexistent")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("PASS: GET /api/skills/nonexistent returns 404")


class TestIndividualSkillRaw:
    """Tests for GET /api/skills/{slug}/raw - raw markdown SKILL.md"""
    
    def test_research_skill_raw_returns_200(self):
        """GET /api/skills/research/raw should return 200"""
        response = requests.get(f"{BASE_URL}/api/skills/research/raw")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: GET /api/skills/research/raw returns 200")
    
    def test_research_skill_raw_is_markdown(self):
        """GET /api/skills/research/raw should return text/markdown"""
        response = requests.get(f"{BASE_URL}/api/skills/research/raw")
        content_type = response.headers.get('content-type', '')
        assert 'text/markdown' in content_type or 'text/plain' in content_type, f"Expected markdown, got {content_type}"
        print(f"PASS: Research skill raw Content-Type is {content_type}")
    
    def test_research_skill_raw_has_frontmatter(self):
        """GET /api/skills/research/raw should have YAML frontmatter"""
        response = requests.get(f"{BASE_URL}/api/skills/research/raw")
        content = response.text
        assert content.startswith('---'), "SKILL.md should start with '---'"
        
        # Check required fields in individual SKILL.md
        required_parts = ['endpoints:', 'invoke:', 'payment:', 'Example Request']
        for part in required_parts:
            assert part in content, f"Research raw SKILL.md missing: {part}"
        
        print(f"PASS: Research raw SKILL.md has frontmatter and required sections")
    
    def test_orchestrator_skill_raw_returns_200(self):
        """GET /api/skills/orchestrator/raw should return 200 with orchestrator details"""
        response = requests.get(f"{BASE_URL}/api/skills/orchestrator/raw")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        content = response.text
        assert 'orchestrator' in content.lower(), "Content should mention orchestrator"
        assert 'workflow' in content.lower() or 'chain' in content.lower(), "Content should mention workflow/chain capabilities"
        print("PASS: GET /api/skills/orchestrator/raw returns 200 with orchestrator details")
    
    def test_trust_score_skill_raw_returns_200(self):
        """GET /api/skills/trust-score/raw should return 200 with trust-score details"""
        response = requests.get(f"{BASE_URL}/api/skills/trust-score/raw")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        content = response.text
        assert 'trust' in content.lower(), "Content should mention trust"
        print("PASS: GET /api/skills/trust-score/raw returns 200 with trust-score details")
    
    def test_nonexistent_skill_raw_returns_404(self):
        """GET /api/skills/nonexistent/raw should return 404"""
        response = requests.get(f"{BASE_URL}/api/skills/nonexistent/raw")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("PASS: GET /api/skills/nonexistent/raw returns 404")


class TestSkillsSearch:
    """Tests for GET /api/skills/search - semantic skill search"""
    
    def test_search_translate_returns_results(self):
        """GET /api/skills/search?q=translate should return translation-related skills"""
        response = requests.get(f"{BASE_URL}/api/skills/search", params={"q": "translate"})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert 'skills' in data, "Response should have 'skills' key"
        assert data['total'] > 0, "Search for 'translate' should return at least 1 result"
        
        # Verify at least one result is translation-related
        skill_names = [s['name'].lower() for s in data['skills']]
        assert any('translate' in name or 'translation' in name for name in skill_names), \
            f"No translation skill found in results: {skill_names}"
        
        print(f"PASS: Search q=translate returns {data['total']} results")
    
    def test_search_trust_returns_trust_agent(self):
        """GET /api/skills/search?q=trust should return Trust & Reputation Agent"""
        response = requests.get(f"{BASE_URL}/api/skills/search", params={"q": "trust"})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data['total'] > 0, "Search for 'trust' should return at least 1 result"
        
        skill_names = [s['name'] for s in data['skills']]
        assert any('trust' in name.lower() or 'reputation' in name.lower() for name in skill_names), \
            f"Trust & Reputation Agent not found in results: {skill_names}"
        
        print(f"PASS: Search q=trust returns {data['total']} results including Trust agent")
    
    def test_search_by_tag_code(self):
        """GET /api/skills/search?tag=code should return code-related skills"""
        response = requests.get(f"{BASE_URL}/api/skills/search", params={"tag": "code"})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data['total'] > 0, "Search for tag=code should return at least 1 result"
        
        # All returned skills should have 'code' in tags
        for skill in data['skills']:
            assert any('code' in t for t in skill.get('tags', [])), \
                f"Skill {skill['name']} doesn't have 'code' tag"
        
        print(f"PASS: Search tag=code returns {data['total']} code-related skills")
    
    def test_search_by_max_price(self):
        """GET /api/skills/search?max_price=0.10 should return only cheap services"""
        response = requests.get(f"{BASE_URL}/api/skills/search", params={"max_price": 0.10})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data['total'] > 0, "Search for max_price=0.10 should return at least 1 result"
        
        # All returned skills should cost <= 0.10
        for skill in data['skills']:
            assert skill.get('price', float('inf')) <= 0.10, \
                f"Skill {skill['name']} price {skill.get('price')} exceeds max_price 0.10"
        
        print(f"PASS: Search max_price=0.10 returns {data['total']} cheap services (all <= $0.10)")
    
    def test_search_by_input_type_image(self):
        """GET /api/skills/search?input_type=image should return image-related skills"""
        response = requests.get(f"{BASE_URL}/api/skills/search", params={"input_type": "image"})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        # Image skills might be limited, just check we get a valid response
        assert 'skills' in data, "Response should have 'skills' key"
        
        # If results exist, verify they handle images
        if data['total'] > 0:
            skill_names = [s['name'] for s in data['skills']]
            print(f"PASS: Search input_type=image returns {data['total']} results: {skill_names}")
        else:
            print(f"PASS: Search input_type=image returns 0 results (may be expected if no image services)")
    
    def test_search_nonexistent_returns_0_results(self):
        """GET /api/skills/search?q=nonexistent should return 0 results"""
        response = requests.get(f"{BASE_URL}/api/skills/search", params={"q": "xyznonexistentquery123"})
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data['total'] == 0, f"Search for nonexistent query should return 0 results, got {data['total']}"
        assert len(data['skills']) == 0, "Skills array should be empty"
        
        print("PASS: Search q=nonexistent returns 0 results")
    
    def test_search_response_structure(self):
        """GET /api/skills/search should return proper structure"""
        response = requests.get(f"{BASE_URL}/api/skills/search", params={"q": "translate"})
        data = response.json()
        
        # Check response structure
        assert 'query' in data, "Response should have 'query' key"
        assert 'total' in data, "Response should have 'total' key"
        assert 'skills' in data, "Response should have 'skills' key"
        
        # Check skill structure in results
        if data['skills']:
            skill = data['skills'][0]
            required_skill_fields = ['slug', 'name', 'description', 'price', 'tags', 'skill_url', 'invoke_url']
            for field in required_skill_fields:
                assert field in skill, f"Skill missing field: {field}"
        
        print("PASS: Search response has proper structure")


class TestSkillsRegistryIntegration:
    """Integration tests verifying consistency across endpoints"""
    
    def test_registry_skill_count_matches_discover(self):
        """Verify /api/skills total matches /api/discover total"""
        skills_response = requests.get(f"{BASE_URL}/api/skills")
        discover_response = requests.get(f"{BASE_URL}/api/discover")
        
        skills_data = skills_response.json()
        discover_data = discover_response.json()
        
        assert skills_data['total_skills'] == discover_data['total'], \
            f"Skills registry has {skills_data['total_skills']} but discover has {discover_data['total']}"
        
        print(f"PASS: Both /api/skills and /api/discover report {skills_data['total_skills']} services")
    
    def test_individual_skill_accessible_via_registry(self):
        """Verify skills listed in registry are accessible individually"""
        registry_response = requests.get(f"{BASE_URL}/api/skills")
        registry_data = registry_response.json()
        
        # Test first 5 skills
        for skill in registry_data['skills'][:5]:
            slug = skill['slug']
            
            # Test JSON endpoint
            json_response = requests.get(f"{BASE_URL}/api/skills/{slug}")
            assert json_response.status_code == 200, f"Skill {slug} JSON endpoint failed"
            
            # Test raw endpoint
            raw_response = requests.get(f"{BASE_URL}/api/skills/{slug}/raw")
            assert raw_response.status_code == 200, f"Skill {slug} raw endpoint failed"
        
        print("PASS: First 5 skills from registry accessible via individual endpoints")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
