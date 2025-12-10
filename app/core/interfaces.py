"""
Core interfaces and abstract base classes for the workflow engine.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Callable
from app.models.workflow import ExecutionResult, ExecutionState


class WorkflowEngineInterface(ABC):
    """Abstract interface for the core workflow engine."""
    
    @abstractmethod
    def create_workflow(self, nodes: Dict[str, Any], edges: List[Dict[str, Any]]) -> str:
        """Creates and stores a workflow, returns unique graph identifier."""
        pass
    
    @abstractmethod
    def execute_workflow(self, graph_id: str, initial_state: Dict[str, Any]) -> ExecutionResult:
        """Runs a workflow and returns execution result."""
        pass
    
    @abstractmethod
    def get_execution_state(self, run_id: str) -> ExecutionState:
        """Returns current execution state for a run."""
        pass


class StateManagerInterface(ABC):
    """Abstract interface for workflow state management."""
    
    @abstractmethod
    def get_state(self, run_id: str) -> Dict[str, Any]:
        """Retrieves current state for a run."""
        pass
    
    @abstractmethod
    def update_state(self, run_id: str, updates: Dict[str, Any]) -> None:
        """Updates state for a run."""
        pass
    
    @abstractmethod
    def create_run(self, graph_id: str, initial_state: Dict[str, Any]) -> str:
        """Creates new execution run and returns run ID."""
        pass


class ToolRegistryInterface(ABC):
    """Abstract interface for the tool registry."""
    
    @abstractmethod
    def register_tool(self, name: str, function: Callable) -> None:
        """Adds a new tool to the registry."""
        pass
    
    @abstractmethod
    def get_tool(self, name: str) -> Callable:
        """Retrieves a tool function by name."""
        pass
    
    @abstractmethod
    def list_tools(self) -> List[str]:
        """Returns list of available tool names."""
        pass


class NodeExecutorInterface(ABC):
    """Abstract interface for node execution."""
    
    @abstractmethod
    def execute_node(self, node_id: str, state: Dict[str, Any]) -> Dict[str, Any]:
        """Executes a node and returns updated state."""
        pass