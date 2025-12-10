"""
Tests for the tool registry implementation.
"""
import pytest
from app.core.tool_registry import ToolRegistry, create_default_registry
from app.core.exceptions import ToolRegistryError


def sample_tool(state):
    """Sample tool function for testing."""
    return {**state, 'processed': True}


def another_tool(state, param1, param2=None):
    """Another sample tool with parameters."""
    return {**state, 'param1': param1, 'param2': param2}


def invalid_tool():
    """Tool with no parameters - should be invalid."""
    return {}


class TestToolRegistry:
    """Test cases for ToolRegistry class."""
    
    def test_register_tool_success(self):
        """Test successful tool registration."""
        registry = ToolRegistry()
        registry.register_tool('sample', sample_tool)
        
        assert registry.tool_exists('sample')
        assert 'sample' in registry.list_tools()
    
    def test_register_tool_invalid_name(self):
        """Test tool registration with invalid names."""
        registry = ToolRegistry()
        
        # Empty name
        with pytest.raises(ToolRegistryError, match="Tool name must be a non-empty string"):
            registry.register_tool('', sample_tool)
        
        # None name
        with pytest.raises(ToolRegistryError, match="Tool name must be a non-empty string"):
            registry.register_tool(None, sample_tool)
        
        # Whitespace only name
        with pytest.raises(ToolRegistryError, match="Tool name must be a non-empty string"):
            registry.register_tool('   ', sample_tool)
    
    def test_register_tool_not_callable(self):
        """Test tool registration with non-callable object."""
        registry = ToolRegistry()
        
        with pytest.raises(ToolRegistryError, match="Tool 'invalid' must be a callable function"):
            registry.register_tool('invalid', 'not_a_function')
    
    def test_register_tool_no_parameters(self):
        """Test tool registration with function that has no parameters."""
        registry = ToolRegistry()
        
        with pytest.raises(ToolRegistryError, match="Tool 'invalid' must accept at least one parameter"):
            registry.register_tool('invalid', invalid_tool)
    
    def test_register_tool_duplicate_name(self):
        """Test registering tool with duplicate name."""
        registry = ToolRegistry()
        registry.register_tool('sample', sample_tool)
        
        with pytest.raises(ToolRegistryError, match="Tool 'sample' is already registered"):
            registry.register_tool('sample', another_tool)
    
    def test_get_tool_success(self):
        """Test successful tool retrieval."""
        registry = ToolRegistry()
        registry.register_tool('sample', sample_tool)
        
        retrieved = registry.get_tool('sample')
        assert retrieved == sample_tool
    
    def test_get_tool_not_found(self):
        """Test retrieving non-existent tool."""
        registry = ToolRegistry()
        
        with pytest.raises(ToolRegistryError, match="Tool 'nonexistent' not found in registry"):
            registry.get_tool('nonexistent')
    
    def test_get_tool_invalid_name(self):
        """Test retrieving tool with invalid name."""
        registry = ToolRegistry()
        
        with pytest.raises(ToolRegistryError, match="Tool name must be a non-empty string"):
            registry.get_tool('')
        
        with pytest.raises(ToolRegistryError, match="Tool name must be a non-empty string"):
            registry.get_tool(None)
    
    def test_list_tools_empty(self):
        """Test listing tools from empty registry."""
        registry = ToolRegistry()
        assert registry.list_tools() == []
    
    def test_list_tools_multiple(self):
        """Test listing multiple tools."""
        registry = ToolRegistry()
        registry.register_tool('tool_b', sample_tool)
        registry.register_tool('tool_a', another_tool)
        
        tools = registry.list_tools()
        assert tools == ['tool_a', 'tool_b']  # Should be sorted
    
    def test_unregister_tool_success(self):
        """Test successful tool unregistration."""
        registry = ToolRegistry()
        registry.register_tool('sample', sample_tool)
        
        assert registry.tool_exists('sample')
        registry.unregister_tool('sample')
        assert not registry.tool_exists('sample')
    
    def test_unregister_tool_not_found(self):
        """Test unregistering non-existent tool."""
        registry = ToolRegistry()
        
        with pytest.raises(ToolRegistryError, match="Tool 'nonexistent' not found in registry"):
            registry.unregister_tool('nonexistent')
    
    def test_clear_registry(self):
        """Test clearing all tools from registry."""
        registry = ToolRegistry()
        registry.register_tool('tool1', sample_tool)
        registry.register_tool('tool2', another_tool)
        
        assert len(registry.list_tools()) == 2
        registry.clear()
        assert len(registry.list_tools()) == 0
    
    def test_tool_exists(self):
        """Test tool existence checking."""
        registry = ToolRegistry()
        
        assert not registry.tool_exists('sample')
        registry.register_tool('sample', sample_tool)
        assert registry.tool_exists('sample')
        
        # Test with invalid names
        assert not registry.tool_exists('')
        assert not registry.tool_exists(None)
    
    def test_name_trimming(self):
        """Test that tool names are properly trimmed."""
        registry = ToolRegistry()
        registry.register_tool('  sample  ', sample_tool)
        
        assert registry.tool_exists('sample')
        assert registry.get_tool('sample') == sample_tool
        assert 'sample' in registry.list_tools()


class TestDefaultRegistry:
    """Test cases for default registry creation."""
    
    def test_create_default_registry(self):
        """Test creating registry with built-in tools."""
        registry = create_default_registry()
        
        expected_tools = [
            'check_complexity',
            'detect_issues', 
            'extract_functions',
            'suggest_improvements'
        ]
        
        tools = registry.list_tools()
        assert tools == expected_tools
        
        # Verify all tools are callable
        for tool_name in expected_tools:
            tool = registry.get_tool(tool_name)
            assert callable(tool)


class TestCodeReviewTools:
    """Test cases for built-in code review tools."""
    
    def test_extract_functions_basic(self):
        """Test basic function extraction."""
        from app.tools.code_review_tools import extract_functions
        
        code = '''
def hello():
    """Say hello."""
    return "Hello"

async def async_func(param):
    return param
'''
        
        state = {'code': code}
        result = extract_functions(state)
        
        assert 'functions' in result
        functions = result['functions']
        assert len(functions) == 2
        
        # Check first function
        assert functions[0]['name'] == 'hello'
        assert functions[0]['docstring'] == 'Say hello.'
        assert not functions[0]['is_async']
        
        # Check second function
        assert functions[1]['name'] == 'async_func'
        assert functions[1]['is_async']
        assert functions[1]['args'] == ['param']
    
    def test_extract_functions_invalid_code(self):
        """Test function extraction with invalid code."""
        from app.tools.code_review_tools import extract_functions
        
        state = {'code': 'def invalid_syntax('}
        result = extract_functions(state)
        
        assert 'error' in result
        assert 'Syntax error' in result['error']
        assert result['functions'] == []
    
    def test_check_complexity_basic(self):
        """Test basic complexity checking."""
        from app.tools.code_review_tools import check_complexity
        
        # Simple code
        simple_code = '''
def simple():
    return 1
'''
        
        state = {'code': simple_code, 'functions': []}
        result = check_complexity(state)
        
        assert 'complexity_score' in result
        assert 'complexity_issues' in result
        assert result['complexity_score'] >= 0
    
    def test_detect_issues_basic(self):
        """Test basic issue detection."""
        from app.tools.code_review_tools import detect_issues
        
        code_with_issues = '''
def no_docstring():
    print("This is a very long line that exceeds the recommended 100 character limit for Python code according to PEP 8 style guide")
    # TODO: Fix this later
    return eval("1+1")
'''
        
        functions = [{'name': 'no_docstring', 'docstring': None}]
        state = {'code': code_with_issues, 'functions': functions}
        result = detect_issues(state)
        
        assert 'issues' in result
        issues = result['issues']
        
        # Should detect multiple issues
        issue_text = ' '.join(issues)
        assert 'missing docstring' in issue_text
        assert 'exceeds 100 characters' in issue_text
        assert 'TODO' in issue_text
        assert 'eval()' in issue_text
    
    def test_suggest_improvements_basic(self):
        """Test basic improvement suggestions."""
        from app.tools.code_review_tools import suggest_improvements
        
        state = {
            'complexity_score': 8,
            'complexity_issues': ['High complexity'],
            'issues': ['Function missing docstring'],
            'functions': []
        }
        
        result = suggest_improvements(state)
        
        assert 'suggestions' in result
        assert 'quality_score' in result
        assert len(result['suggestions']) > 0
        assert 0 <= result['quality_score'] <= 10