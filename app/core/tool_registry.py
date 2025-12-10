"""
Tool registry implementation for the workflow engine.
"""
import inspect
from typing import Any, Callable, Dict, List
from app.core.interfaces import ToolRegistryInterface
from app.core.exceptions import ToolRegistryError


class ToolRegistry(ToolRegistryInterface):
    """
    Implementation of the tool registry for storing and managing reusable functions.
    
    The registry validates function signatures during registration and provides
    access to registered tools for workflow execution.
    """
    
    def __init__(self):
        """Initialize the tool registry with empty storage."""
        self._tools: Dict[str, Callable] = {}
    
    def register_tool(self, name: str, function: Callable) -> None:
        """
        Adds a new tool to the registry with validation.
        
        Args:
            name: Unique identifier for the tool
            function: Callable function to register
            
        Raises:
            ToolRegistryError: If name is invalid, function is not callable,
                             or name already exists
        """
        if not name or not isinstance(name, str) or not name.strip():
            raise ToolRegistryError("Tool name must be a non-empty string")
        
        name = name.strip()
        
        if not callable(function):
            raise ToolRegistryError(f"Tool '{name}' must be a callable function")
        
        # Validate function signature
        try:
            sig = inspect.signature(function)
            # Ensure function has at least one parameter for state
            if len(sig.parameters) == 0:
                raise ToolRegistryError(
                    f"Tool '{name}' must accept at least one parameter (state)"
                )
        except (ValueError, TypeError) as e:
            raise ToolRegistryError(f"Invalid function signature for tool '{name}': {e}")
        
        if name in self._tools:
            raise ToolRegistryError(f"Tool '{name}' is already registered")
        
        self._tools[name] = function
    
    def get_tool(self, name: str) -> Callable:
        """
        Retrieves a tool function by name.
        
        Args:
            name: Name of the tool to retrieve
            
        Returns:
            The registered callable function
            
        Raises:
            ToolRegistryError: If tool name is invalid or not found
        """
        if not name or not isinstance(name, str) or not name.strip():
            raise ToolRegistryError("Tool name must be a non-empty string")
        
        name = name.strip()
        
        if name not in self._tools:
            raise ToolRegistryError(f"Tool '{name}' not found in registry")
        
        return self._tools[name]
    
    def list_tools(self) -> List[str]:
        """
        Returns list of available tool names.
        
        Returns:
            Sorted list of registered tool names
        """
        return sorted(self._tools.keys())
    
    def unregister_tool(self, name: str) -> None:
        """
        Removes a tool from the registry.
        
        Args:
            name: Name of the tool to remove
            
        Raises:
            ToolRegistryError: If tool name is invalid or not found
        """
        if not name or not isinstance(name, str) or not name.strip():
            raise ToolRegistryError("Tool name must be a non-empty string")
        
        name = name.strip()
        
        if name not in self._tools:
            raise ToolRegistryError(f"Tool '{name}' not found in registry")
        
        del self._tools[name]
    
    def clear(self) -> None:
        """Remove all tools from the registry."""
        self._tools.clear()
    
    def tool_exists(self, name: str) -> bool:
        """
        Check if a tool exists in the registry.
        
        Args:
            name: Name of the tool to check
            
        Returns:
            True if tool exists, False otherwise
        """
        if not name or not isinstance(name, str):
            return False
        return name.strip() in self._tools


def create_default_registry() -> ToolRegistry:
    """
    Create a tool registry with built-in code review tools.
    
    Returns:
        ToolRegistry instance with pre-registered tools
    """
    from app.tools.code_review_tools import (
        extract_functions,
        check_complexity,
        detect_issues,
        suggest_improvements
    )
    
    registry = ToolRegistry()
    
    # Register built-in code review tools
    registry.register_tool('extract_functions', extract_functions)
    registry.register_tool('check_complexity', check_complexity)
    registry.register_tool('detect_issues', detect_issues)
    registry.register_tool('suggest_improvements', suggest_improvements)
    
    return registry