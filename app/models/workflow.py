"""
Pydantic models for workflow definitions and execution state.
"""
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator
from datetime import datetime


class ExecutionStatus(str, Enum):
    """Execution status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class LogEntry(BaseModel):
    """Execution log entry."""
    timestamp: datetime = Field(default_factory=datetime.now, description="Log entry timestamp")
    node_id: str = Field(..., min_length=1, description="Node that generated this log entry")
    message: str = Field(..., min_length=1, description="Log message")
    level: str = Field("info", description="Log level (info, warning, error)")
    data: Optional[Dict[str, Any]] = Field(None, description="Additional log data")
    
    @field_validator('node_id', 'message')
    @classmethod
    def validate_required_strings(cls, v):
        if not v or not v.strip():
            raise ValueError('Required string fields cannot be empty or whitespace')
        return v.strip()
    
    @field_validator('level')
    @classmethod
    def validate_level(cls, v):
        valid_levels = {'debug', 'info', 'warning', 'error', 'critical'}
        if v.lower() not in valid_levels:
            raise ValueError(f'Log level must be one of: {", ".join(valid_levels)}')
        return v.lower()


class NodeDefinition(BaseModel):
    """Definition of a workflow node."""
    id: str = Field(..., min_length=1, description="Unique node identifier")
    function_name: str = Field(..., min_length=1, description="Name of the function to execute")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Parameters for the function")
    next_nodes: List[str] = Field(default_factory=list, description="List of possible next node IDs")
    loop_condition: Optional[str] = Field(None, description="Optional loop condition expression")
    
    @field_validator('id')
    @classmethod
    def validate_id(cls, v):
        if not v or not v.strip():
            raise ValueError('Node ID cannot be empty or whitespace')
        return v.strip()
    
    @field_validator('function_name')
    @classmethod
    def validate_function_name(cls, v):
        if not v or not v.strip():
            raise ValueError('Function name cannot be empty or whitespace')
        return v.strip()
    
    @field_validator('next_nodes')
    @classmethod
    def validate_next_nodes(cls, v):
        # Check for duplicates
        if len(v) != len(set(v)):
            raise ValueError('Next nodes list cannot contain duplicates')
        # Check for empty strings
        for node_id in v:
            if not node_id or not node_id.strip():
                raise ValueError('Next node IDs cannot be empty or whitespace')
        return [node_id.strip() for node_id in v]


class EdgeDefinition(BaseModel):
    """Definition of a workflow edge."""
    from_node: str = Field(..., min_length=1, description="Source node ID")
    to_node: str = Field(..., min_length=1, description="Target node ID")
    condition: Optional[str] = Field(None, description="Optional condition expression")
    
    @field_validator('from_node', 'to_node')
    @classmethod
    def validate_node_ids(cls, v):
        if not v or not v.strip():
            raise ValueError('Node IDs cannot be empty or whitespace')
        return v.strip()
    
    @model_validator(mode='after')
    def validate_edge(self):
        if self.from_node == self.to_node:
            raise ValueError('Edge cannot connect a node to itself')
        return self


class WorkflowDefinition(BaseModel):
    """Complete workflow definition."""
    id: str = Field(..., min_length=1, description="Unique workflow identifier")
    nodes: Dict[str, NodeDefinition] = Field(..., min_length=1, description="Dictionary of nodes by ID")
    edges: List[EdgeDefinition] = Field(default_factory=list, description="List of edges connecting nodes")
    entry_point: str = Field(..., min_length=1, description="ID of the starting node")
    
    @field_validator('id')
    @classmethod
    def validate_id(cls, v):
        if not v or not v.strip():
            raise ValueError('Workflow ID cannot be empty or whitespace')
        return v.strip()
    
    @field_validator('entry_point')
    @classmethod
    def validate_entry_point(cls, v):
        if not v or not v.strip():
            raise ValueError('Entry point cannot be empty or whitespace')
        return v.strip()
    
    @model_validator(mode='after')
    def validate_workflow_consistency(self):
        if not self.nodes:
            raise ValueError('Workflow must contain at least one node')
        
        # Validate entry point exists in nodes
        if self.entry_point not in self.nodes:
            raise ValueError(f'Entry point "{self.entry_point}" must exist in nodes')
        
        # Validate all edge references exist in nodes
        for edge in self.edges:
            if edge.from_node not in self.nodes:
                raise ValueError(f'Edge from_node "{edge.from_node}" does not exist in nodes')
            if edge.to_node not in self.nodes:
                raise ValueError(f'Edge to_node "{edge.to_node}" does not exist in nodes')
        
        # Validate next_nodes references exist in nodes
        for node_id, node in self.nodes.items():
            for next_node in node.next_nodes:
                if next_node not in self.nodes:
                    raise ValueError(f'Node "{node_id}" references non-existent next_node "{next_node}"')
        
        # Ensure node IDs match their dictionary keys
        for node_id, node in self.nodes.items():
            if node.id != node_id:
                raise ValueError(f'Node ID "{node.id}" does not match dictionary key "{node_id}"')
        
        return self


class ExecutionState(BaseModel):
    """Current execution state of a workflow run."""
    run_id: str = Field(..., min_length=1, description="Unique run identifier")
    graph_id: str = Field(..., min_length=1, description="Workflow graph identifier")
    current_node: Optional[str] = Field(None, description="Currently executing node ID")
    state: Dict[str, Any] = Field(default_factory=dict, description="Current workflow state")
    status: ExecutionStatus = Field(ExecutionStatus.PENDING, description="Execution status")
    execution_log: List[LogEntry] = Field(default_factory=list, description="Execution log entries")
    created_at: datetime = Field(default_factory=datetime.now, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.now, description="Last update timestamp")
    
    @field_validator('run_id', 'graph_id')
    @classmethod
    def validate_ids(cls, v):
        if not v or not v.strip():
            raise ValueError('IDs cannot be empty or whitespace')
        return v.strip()
    
    @field_validator('current_node')
    @classmethod
    def validate_current_node(cls, v):
        if v is not None and (not v or not v.strip()):
            raise ValueError('Current node ID cannot be empty or whitespace if provided')
        return v.strip() if v else None


class ExecutionResult(BaseModel):
    """Result of workflow execution."""
    run_id: str = Field(..., min_length=1, description="Unique run identifier")
    final_state: Dict[str, Any] = Field(..., description="Final workflow state")
    execution_log: List[LogEntry] = Field(..., description="Complete execution log")
    status: ExecutionStatus = Field(..., description="Final execution status")
    
    @field_validator('run_id')
    @classmethod
    def validate_run_id(cls, v):
        if not v or not v.strip():
            raise ValueError('Run ID cannot be empty or whitespace')
        return v.strip()