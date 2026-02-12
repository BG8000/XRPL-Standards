"""
Test suite for SDK Plugin Module Structure

Tests:
- Semantic Kernel Plugin exports and structure
- AutoGen Plugin exports and structure
- Python SDK pyproject.toml configuration
- JavaScript SDK package.json configuration
"""

import pytest
import sys
import os
import json

# Add SDK path for imports
sys.path.insert(0, '/app/sdk/python')


class TestSemanticKernelPlugin:
    """Test Semantic Kernel Plugin module structure"""
    
    def test_semantic_kernel_plugin_imports(self):
        """Semantic Kernel Plugin can be imported"""
        from plugins.semantic_kernel_plugin import NexusSemanticKernelPlugin
        assert NexusSemanticKernelPlugin is not None
        
    def test_semantic_kernel_plugin_create_function(self):
        """create_nexus_plugin function exists"""
        from plugins.semantic_kernel_plugin import create_nexus_plugin
        assert callable(create_nexus_plugin)
        
    def test_semantic_kernel_available_flag(self):
        """SEMANTIC_KERNEL_AVAILABLE flag exists"""
        from plugins.semantic_kernel_plugin import SEMANTIC_KERNEL_AVAILABLE
        assert isinstance(SEMANTIC_KERNEL_AVAILABLE, bool)
        
    def test_semantic_kernel_plugin_has_version(self):
        """NexusSemanticKernelPlugin has VERSION attribute"""
        from plugins.semantic_kernel_plugin import NexusSemanticKernelPlugin
        assert hasattr(NexusSemanticKernelPlugin, 'VERSION')
        assert NexusSemanticKernelPlugin.VERSION == "1.0.0"
        
    def test_semantic_kernel_plugin_methods(self):
        """NexusSemanticKernelPlugin has required methods"""
        from plugins.semantic_kernel_plugin import NexusSemanticKernelPlugin
        
        plugin = NexusSemanticKernelPlugin(api_key="test_key")
        
        # Discovery methods
        assert hasattr(plugin, 'search_services')
        assert hasattr(plugin, 'get_service')
        assert hasattr(plugin, 'get_trending')
        
        # Execution methods
        assert hasattr(plugin, 'sandbox_execute')
        assert hasattr(plugin, 'execute_service')
        assert hasattr(plugin, 'smart_execute')
        
        # Account methods
        assert hasattr(plugin, 'get_balance')
        assert hasattr(plugin, 'get_usage_stats')
        
        # AI methods
        assert hasattr(plugin, 'recommend_services')
        assert hasattr(plugin, 'enhance_description')
        
    def test_semantic_kernel_plugin_all_exports(self):
        """__all__ exports are correct"""
        from plugins import semantic_kernel_plugin
        
        expected_exports = [
            "NexusSemanticKernelPlugin",
            "create_nexus_plugin",
            "SEMANTIC_KERNEL_AVAILABLE"
        ]
        
        for export in expected_exports:
            assert export in semantic_kernel_plugin.__all__


class TestAutoGenPlugin:
    """Test AutoGen Plugin module structure"""
    
    def test_autogen_plugin_imports(self):
        """AutoGen Plugin can be imported"""
        from plugins.autogen_plugin import NexusAutoGenPlugin
        assert NexusAutoGenPlugin is not None
        
    def test_autogen_create_tools_function(self):
        """create_nexus_tools function exists"""
        from plugins.autogen_plugin import create_nexus_tools
        assert callable(create_nexus_tools)
        
    def test_autogen_tool_executor_function(self):
        """create_tool_executor function exists"""
        from plugins.autogen_plugin import create_tool_executor
        assert callable(create_tool_executor)
        
    def test_autogen_plugin_has_version(self):
        """NexusAutoGenPlugin has VERSION attribute"""
        from plugins.autogen_plugin import NexusAutoGenPlugin
        assert hasattr(NexusAutoGenPlugin, 'VERSION')
        assert NexusAutoGenPlugin.VERSION == "1.0.0"
        
    def test_autogen_plugin_methods(self):
        """NexusAutoGenPlugin has required methods"""
        from plugins.autogen_plugin import NexusAutoGenPlugin
        
        plugin = NexusAutoGenPlugin(api_key="test_key")
        
        # Sync methods
        assert hasattr(plugin, 'search_services')
        assert hasattr(plugin, 'get_service')
        assert hasattr(plugin, 'get_trending')
        assert hasattr(plugin, 'execute')
        assert hasattr(plugin, 'get_balance')
        assert hasattr(plugin, 'get_usage')
        assert hasattr(plugin, 'get_recommendations')
        
        # Async methods
        assert hasattr(plugin, 'search_services_async')
        assert hasattr(plugin, 'execute_async')
        
    def test_autogen_create_tools_returns_list(self):
        """create_nexus_tools returns a list of tool definitions"""
        from plugins.autogen_plugin import create_nexus_tools
        
        tools = create_nexus_tools(api_key="test_key")
        
        assert isinstance(tools, list)
        assert len(tools) > 0
        
    def test_autogen_tools_have_correct_structure(self):
        """AutoGen tools have correct structure"""
        from plugins.autogen_plugin import create_nexus_tools
        
        tools = create_nexus_tools(api_key="test_key")
        
        for tool in tools:
            assert "type" in tool
            assert tool["type"] == "function"
            assert "function" in tool
            assert "name" in tool["function"]
            assert "description" in tool["function"]
            assert "parameters" in tool["function"]
            
    def test_autogen_tools_include_expected_functions(self):
        """AutoGen tools include expected function names"""
        from plugins.autogen_plugin import create_nexus_tools
        
        tools = create_nexus_tools(api_key="test_key")
        tool_names = [t["function"]["name"] for t in tools]
        
        expected_names = [
            "nexus_search_services",
            "nexus_get_service",
            "nexus_execute",
            "nexus_get_trending",
            "nexus_get_recommendations",
            "nexus_get_balance"
        ]
        
        for name in expected_names:
            assert name in tool_names, f"Missing tool: {name}"
            
    def test_autogen_plugin_all_exports(self):
        """__all__ exports are correct"""
        from plugins import autogen_plugin
        
        expected_exports = [
            "NexusAutoGenPlugin",
            "create_nexus_tools",
            "create_tool_executor"
        ]
        
        for export in expected_exports:
            assert export in autogen_plugin.__all__


class TestPluginsInit:
    """Test plugins __init__.py exports"""
    
    def test_plugins_version(self):
        """plugins package has version"""
        from plugins import __version__
        assert __version__ == "2.0.0"
        
    def test_plugins_semantic_kernel_exports(self):
        """Semantic Kernel exports available from plugins package"""
        from plugins import (
            NexusSemanticKernelPlugin,
            create_semantic_kernel_plugin,
            SEMANTIC_KERNEL_AVAILABLE
        )
        assert NexusSemanticKernelPlugin is not None
        assert callable(create_semantic_kernel_plugin)
        
    def test_plugins_autogen_exports(self):
        """AutoGen exports available from plugins package"""
        from plugins import (
            NexusAutoGenPlugin,
            create_autogen_tools,
            create_tool_executor
        )
        assert NexusAutoGenPlugin is not None
        assert callable(create_autogen_tools)
        assert callable(create_tool_executor)


class TestPythonSDKConfig:
    """Test Python SDK pyproject.toml configuration"""
    
    @pytest.fixture
    def pyproject_config(self):
        """Load pyproject.toml"""
        import tomllib
        with open('/app/sdk/python/pyproject.toml', 'rb') as f:
            return tomllib.load(f)
            
    def test_pyproject_name(self, pyproject_config):
        """pyproject.toml has correct name"""
        assert pyproject_config['project']['name'] == 'nexus-aimarket-sdk'
        
    def test_pyproject_version(self, pyproject_config):
        """pyproject.toml has version 2.0.0"""
        assert pyproject_config['project']['version'] == '2.0.0'
        
    def test_pyproject_python_requires(self, pyproject_config):
        """pyproject.toml requires Python 3.9+"""
        assert pyproject_config['project']['requires-python'] == '>=3.9'
        
    def test_pyproject_license(self, pyproject_config):
        """pyproject.toml has MIT license"""
        assert pyproject_config['project']['license']['text'] == 'MIT'
        
    def test_pyproject_has_semantic_kernel_optional_dep(self, pyproject_config):
        """pyproject.toml has semantic-kernel optional dependency"""
        optional_deps = pyproject_config['project']['optional-dependencies']
        assert 'semantic-kernel' in optional_deps
        
    def test_pyproject_has_autogen_optional_dep(self, pyproject_config):
        """pyproject.toml has autogen optional dependency"""
        optional_deps = pyproject_config['project']['optional-dependencies']
        assert 'autogen' in optional_deps
        
    def test_pyproject_has_all_optional_dep(self, pyproject_config):
        """pyproject.toml has 'all' optional dependency"""
        optional_deps = pyproject_config['project']['optional-dependencies']
        assert 'all' in optional_deps
        
    def test_pyproject_has_autogpt_entry_point(self, pyproject_config):
        """pyproject.toml has AutoGPT entry point"""
        entry_points = pyproject_config['project']['entry-points']
        assert 'autogpt.plugins' in entry_points
        assert 'nexus' in entry_points['autogpt.plugins']


class TestJavaScriptSDKConfig:
    """Test JavaScript SDK package.json configuration"""
    
    @pytest.fixture
    def package_json(self):
        """Load package.json"""
        with open('/app/sdk/javascript/package.json', 'r') as f:
            return json.load(f)
            
    def test_package_name(self, package_json):
        """package.json has correct name"""
        assert package_json['name'] == '@nexus/aimarket-sdk'
        
    def test_package_version(self, package_json):
        """package.json has version 2.0.0"""
        assert package_json['version'] == '2.0.0'
        
    def test_package_license(self, package_json):
        """package.json has MIT license"""
        assert package_json['license'] == 'MIT'
        
    def test_package_main_entry(self, package_json):
        """package.json has main entry point"""
        assert package_json['main'] == 'dist/index.js'
        
    def test_package_module_entry(self, package_json):
        """package.json has module entry point"""
        assert package_json['module'] == 'dist/index.mjs'
        
    def test_package_types_entry(self, package_json):
        """package.json has types entry point"""
        assert package_json['types'] == 'dist/index.d.ts'
        
    def test_package_exports(self, package_json):
        """package.json has exports field"""
        assert 'exports' in package_json
        assert '.' in package_json['exports']
        assert './langchain' in package_json['exports']
        
    def test_package_node_engine(self, package_json):
        """package.json requires Node 18+"""
        assert package_json['engines']['node'] == '>=18.0.0'
        
    def test_package_has_langchain_peer_dep(self, package_json):
        """package.json has langchain as optional peer dependency"""
        assert 'langchain' in package_json['peerDependencies']
        assert package_json['peerDependenciesMeta']['langchain']['optional'] == True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
