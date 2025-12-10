"""
State management system for workflow execution.
"""
import uuid
import json
from typing import Any, Dict, Optional, Union
from datetime import datetime
from app.core.interfaces import StateManagerInterface
from app.models.workflow import ExecutionState, ExecutionStatus, LogEntry
from app.core.exceptions import StateNotFoundError, InvalidStateError
from app.core.logging_system import execution_logger, LogLevel, LogCategory


class StateManager(StateManagerInterface):
    """
    Manages workflow execution state with in-memory persistence.
    
    Handles state storage, retrieval, and updates for workflow runs.
    Provides run ID generation and management capabilities with comprehensive
    validation and error handling.
    """
    
    def __init__(self):
        """Initialize the state manager with empty storage."""
        self._states: Dict[str, ExecutionState] = {}
        self._run_to_graph: Dict[str, str] = {}
        self._max_state_size = 10 * 1024 * 1024  # 10MB limit for state data
    
    def _validate_state_data(self, state_data: Any) -> None:
        """
        Validates state data for correctness and safety.
        
        Args:
            state_data: State data to validate
            
        Raises:
            InvalidStateError: If state data is invalid
        """
        if state_data is None:
            return  # None is valid for empty state
        
        if not isinstance(state_data, dict):
            raise InvalidStateError("State data must be a dictionary")
        
        # Check for JSON serializability (ensures data can be persisted)
        try:
            serialized = json.dumps(state_data, default=str)
            if len(serialized) > self._max_state_size:
                raise InvalidStateError(f"State data exceeds maximum size limit of {self._max_state_size} bytes")
        except (TypeError, ValueError) as e:
            raise InvalidStateError(f"State data must be JSON serializable: {str(e)}")
        
        # Check for reserved keys that might conflict with system operations
        reserved_keys = {'__run_id__', '__graph_id__', '__system__', '__internal__'}
        for key in state_data.keys():
            if key in reserved_keys:
                raise InvalidStateError(f"State cannot contain reserved key: {key}")
            if not isinstance(key, str):
                raise InvalidStateError("All state keys must be strings")
    
    def _validate_run_id(self, run_id: str) -> str:
        """
        Validates and normalizes run ID.
        
        Args:
            run_id: Run ID to validate
            
        Returns:
            Normalized run ID
            
        Raises:
            InvalidStateError: If run ID is invalid
        """
        if not run_id:
            raise InvalidStateError("Run ID cannot be empty or None")
        
        if not isinstance(run_id, str):
            raise InvalidStateError("Run ID must be a string")
        
        normalized = run_id.strip()
        if not normalized:
            raise InvalidStateError("Run ID cannot be empty or whitespace")
        
        # Basic UUID format validation (optional but recommended)
        if len(normalized) < 8:
            raise InvalidStateError("Run ID must be at least 8 characters long")
        
        return normalized
    
    def _safe_state_copy(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Creates a safe deep copy of state data.
        
        Args:
            state: State to copy
            
        Returns:
            Deep copy of state
            
        Raises:
            InvalidStateError: If state cannot be copied safely
        """
        try:
            # Use JSON serialization for deep copy to ensure data integrity
            return json.loads(json.dumps(state, default=str))
        except (TypeError, ValueError) as e:
            raise InvalidStateError(f"Cannot safely copy state data: {str(e)}")
    
    def get_state(self, run_id: str) -> Dict[str, Any]:
        """
        Retrieves current state for a run.
        
        Args:
            run_id: Unique run identifier
            
        Returns:
            Current state dictionary
            
        Raises:
            StateNotFoundError: If run_id doesn't exist
            InvalidStateError: If run_id is invalid
        """
        run_id = self._validate_run_id(run_id)
        
        if run_id not in self._states:
            raise StateNotFoundError(f"No state found for run ID: {run_id}")
        
        execution_state = self._states[run_id]
        return self._safe_state_copy(execution_state.state)
    
    def update_state(self, run_id: str, updates: Dict[str, Any]) -> None:
        """
        Updates state for a run with comprehensive validation.
        
        Args:
            run_id: Unique run identifier
            updates: Dictionary of state updates to apply
            
        Raises:
            StateNotFoundError: If run_id doesn't exist
            InvalidStateError: If updates are invalid
        """
        run_id = self._validate_run_id(run_id)
        
        if updates is None:
            raise InvalidStateError("Updates cannot be None")
        
        if not isinstance(updates, dict):
            raise InvalidStateError("Updates must be a dictionary")
        
        # Validate the updates data
        self._validate_state_data(updates)
        
        if run_id not in self._states:
            raise StateNotFoundError(f"No state found for run ID: {run_id}")
        
        execution_state = self._states[run_id]
        
        # Create a copy of current state and apply updates
        try:
            # Log state update
            execution_logger.log_state_operation(
                run_id=run_id,
                operation="update_state",
                message=f"Updating state with {len(updates)} changes",
                level=LogLevel.DEBUG,
                data={
                    "update_keys": list(updates.keys()),
                    "state_size_before": len(execution_state.state),
                    "updates_size": len(updates)
                }
            )
            
            new_state = self._safe_state_copy(execution_state.state)
            new_state.update(updates)
            
            # Validate the resulting state
            self._validate_state_data(new_state)
            
            # Apply the validated updates
            execution_state.state = new_state
            execution_state.updated_at = datetime.now()
            
            # Store the updated state
            self._states[run_id] = execution_state
            
            # Log successful update
            execution_logger.log_state_operation(
                run_id=run_id,
                operation="update_state",
                message=f"Successfully updated state",
                level=LogLevel.DEBUG,
                data={
                    "state_size_after": len(new_state),
                    "total_keys": len(new_state)
                }
            )
            
        except Exception as e:
            # Log update failure
            execution_logger.log_error(
                message=f"Failed to update state for run '{run_id}'",
                exception=e,
                category=LogCategory.STATE_MANAGEMENT,
                run_id=run_id,
                operation="update_state",
                data={"update_keys": list(updates.keys()) if updates else []}
            )
            raise InvalidStateError(f"Failed to update state: {str(e)}")
    
    def create_run(self, graph_id: str, initial_state: Dict[str, Any]) -> str:
        """
        Creates new execution run and returns run ID with full validation.
        
        Args:
            graph_id: Workflow graph identifier
            initial_state: Initial state for the workflow execution
            
        Returns:
            Unique run identifier
            
        Raises:
            InvalidStateError: If inputs are invalid
        """
        if not graph_id or not isinstance(graph_id, str):
            raise InvalidStateError("Graph ID must be a non-empty string")
        
        graph_id = graph_id.strip()
        if not graph_id:
            raise InvalidStateError("Graph ID cannot be empty or whitespace")
        
        if initial_state is None:
            initial_state = {}
        
        if not isinstance(initial_state, dict):
            raise InvalidStateError("Initial state must be a dictionary")
        
        # Validate initial state data
        self._validate_state_data(initial_state)
        
        # Generate unique run ID
        run_id = str(uuid.uuid4())
        
        try:
            # Log run creation
            execution_logger.log_state_operation(
                run_id=run_id,
                operation="create_run",
                message=f"Creating new execution run for graph '{graph_id}'",
                level=LogLevel.INFO,
                data={
                    "graph_id": graph_id,
                    "initial_state_size": len(initial_state),
                    "initial_state_keys": list(initial_state.keys())
                }
            )
            
            # Create safe copy of initial state
            safe_initial_state = self._safe_state_copy(initial_state)
            
            # Create execution state
            execution_state = ExecutionState(
                run_id=run_id,
                graph_id=graph_id,
                current_node=None,
                state=safe_initial_state,
                status=ExecutionStatus.PENDING,
                execution_log=[],
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            # Store the state
            self._states[run_id] = execution_state
            self._run_to_graph[run_id] = graph_id
            
            # Log successful creation
            execution_logger.log_state_operation(
                run_id=run_id,
                operation="create_run",
                message=f"Successfully created execution run '{run_id}'",
                level=LogLevel.INFO,
                data={"run_id": run_id, "graph_id": graph_id}
            )
            
            return run_id
            
        except Exception as e:
            # Log creation failure
            execution_logger.log_error(
                message=f"Failed to create run for graph '{graph_id}'",
                exception=e,
                category=LogCategory.STATE_MANAGEMENT,
                operation="create_run",
                data={"graph_id": graph_id}
            )
            raise InvalidStateError(f"Failed to create run: {str(e)}")
    
    def get_execution_state(self, run_id: str) -> ExecutionState:
        """
        Retrieves complete execution state for a run.
        
        Args:
            run_id: Unique run identifier
            
        Returns:
            Complete ExecutionState object
            
        Raises:
            StateNotFoundError: If run_id doesn't exist
            InvalidStateError: If run_id is invalid
        """
        run_id = self._validate_run_id(run_id)
        
        if run_id not in self._states:
            raise StateNotFoundError(f"No state found for run ID: {run_id}")
        
        try:
            return self._states[run_id].model_copy(deep=True)
        except Exception as e:
            raise InvalidStateError(f"Failed to retrieve execution state: {str(e)}")
    
    def update_execution_state(self, run_id: str, **kwargs) -> None:
        """
        Updates execution state fields with validation.
        
        Args:
            run_id: Unique run identifier
            **kwargs: Fields to update (current_node, status, etc.)
            
        Raises:
            StateNotFoundError: If run_id doesn't exist
            InvalidStateError: If updates are invalid
        """
        run_id = self._validate_run_id(run_id)
        
        if run_id not in self._states:
            raise StateNotFoundError(f"No state found for run ID: {run_id}")
        
        execution_state = self._states[run_id]
        
        try:
            # Validate and update allowed fields
            if 'current_node' in kwargs:
                current_node = kwargs['current_node']
                if current_node is not None:
                    if not isinstance(current_node, str):
                        raise InvalidStateError("Current node must be a string or None")
                    current_node = current_node.strip()
                    if not current_node:
                        raise InvalidStateError("Current node cannot be empty string")
                execution_state.current_node = current_node
            
            if 'status' in kwargs:
                status = kwargs['status']
                if not isinstance(status, ExecutionStatus):
                    raise InvalidStateError("Status must be an ExecutionStatus enum value")
                execution_state.status = status
            
            # Validate status transitions
            if execution_state.status == ExecutionStatus.COMPLETED and execution_state.current_node is not None:
                # When completed, current_node should typically be None
                pass  # Allow for flexibility in implementation
            
            execution_state.updated_at = datetime.now()
            self._states[run_id] = execution_state
            
        except Exception as e:
            if isinstance(e, InvalidStateError):
                raise
            raise InvalidStateError(f"Failed to update execution state: {str(e)}")
    
    def add_log_entry(self, run_id: str, log_entry: LogEntry) -> None:
        """
        Adds a log entry to the execution state with validation.
        
        Args:
            run_id: Unique run identifier
            log_entry: Log entry to add
            
        Raises:
            StateNotFoundError: If run_id doesn't exist
            InvalidStateError: If log_entry is invalid
        """
        run_id = self._validate_run_id(run_id)
        
        if not isinstance(log_entry, LogEntry):
            raise InvalidStateError("Log entry must be a LogEntry instance")
        
        if run_id not in self._states:
            raise StateNotFoundError(f"No state found for run ID: {run_id}")
        
        try:
            # Validate log entry by attempting to serialize it
            log_entry.model_dump()
            
            execution_state = self._states[run_id]
            execution_state.execution_log.append(log_entry)
            execution_state.updated_at = datetime.now()
            self._states[run_id] = execution_state
            
        except Exception as e:
            raise InvalidStateError(f"Failed to add log entry: {str(e)}")
    
    def list_runs(self, graph_id: Optional[str] = None) -> Dict[str, ExecutionState]:
        """
        Lists all runs, optionally filtered by graph_id.
        
        Args:
            graph_id: Optional graph ID to filter by
            
        Returns:
            Dictionary of run_id -> ExecutionState
        """
        if graph_id is None:
            return {run_id: state.model_copy(deep=True) for run_id, state in self._states.items()}
        
        graph_id = graph_id.strip()
        return {
            run_id: state.model_copy(deep=True) 
            for run_id, state in self._states.items() 
            if state.graph_id == graph_id
        }
    
    def delete_run(self, run_id: str) -> None:
        """
        Deletes a run and its associated state with validation.
        
        Args:
            run_id: Unique run identifier
            
        Raises:
            StateNotFoundError: If run_id doesn't exist
            InvalidStateError: If run_id is invalid
        """
        run_id = self._validate_run_id(run_id)
        
        if run_id not in self._states:
            raise StateNotFoundError(f"No state found for run ID: {run_id}")
        
        try:
            del self._states[run_id]
            if run_id in self._run_to_graph:
                del self._run_to_graph[run_id]
        except Exception as e:
            raise InvalidStateError(f"Failed to delete run: {str(e)}")
    
    def validate_state_integrity(self) -> Dict[str, Any]:
        """
        Validates the integrity of all stored states.
        
        Returns:
            Dictionary with validation results
        """
        results = {
            'total_runs': len(self._states),
            'valid_runs': 0,
            'invalid_runs': [],
            'orphaned_mappings': []
        }
        
        # Check each stored state
        for run_id, execution_state in self._states.items():
            try:
                # Validate the execution state model
                execution_state.model_validate(execution_state.model_dump())
                
                # Validate state data
                self._validate_state_data(execution_state.state)
                
                results['valid_runs'] += 1
                
            except Exception as e:
                results['invalid_runs'].append({
                    'run_id': run_id,
                    'error': str(e)
                })
        
        # Check for orphaned run-to-graph mappings
        for run_id in self._run_to_graph:
            if run_id not in self._states:
                results['orphaned_mappings'].append(run_id)
        
        return results