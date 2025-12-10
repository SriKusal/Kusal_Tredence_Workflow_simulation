"""
Custom exceptions for the workflow engine.
"""


class WorkflowEngineError(Exception):
    """Base exception for workflow engine errors."""
    pass


class WorkflowNotFoundError(WorkflowEngineError):
    """Raised when a workflow is not found."""
    pass


class RunNotFoundError(WorkflowEngineError):
    """Raised when a run is not found."""
    pass


class InvalidWorkflowError(WorkflowEngineError):
    """Raised when a workflow definition is invalid."""
    pass


class NodeExecutionError(WorkflowEngineError):
    """Raised when node execution fails."""
    pass


class ToolNotFoundError(WorkflowEngineError):
    """Raised when a tool is not found in the registry."""
    pass


class StateValidationError(WorkflowEngineError):
    """Raised when state validation fails."""
    pass


class InfiniteLoopError(WorkflowEngineError):
    """Raised when infinite loop is detected."""
    pass


class ToolRegistryError(WorkflowEngineError):
    """Raised when tool registry operations fail."""
    pass


class StateNotFoundError(WorkflowEngineError):
    """Raised when a state is not found."""
    pass


class InvalidStateError(WorkflowEngineError):
    """Raised when state data is invalid."""
    pass