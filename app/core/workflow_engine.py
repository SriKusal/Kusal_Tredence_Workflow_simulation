"""
Core workflow engine implementation.
"""
import uuid
from typing import Any, Dict, List, Optional
from app.core.interfaces import WorkflowEngineInterface, StateManagerInterface, ToolRegistryInterface
from app.models.workflow import (
    WorkflowDefinition, NodeDefinition, EdgeDefinition, 
    ExecutionResult, ExecutionState, ExecutionStatus, LogEntry
)
from app.core.exceptions import WorkflowEngineError, StateNotFoundError
from app.core.state_manager import StateManager
from app.core.tool_registry import ToolRegistry
from app.core.logging_system import execution_logger, LogLevel, LogCategory


class WorkflowEngine(WorkflowEngineInterface):
    """
    Core workflow engine that manages and executes workflows.
    
    Handles workflow creation, storage, retrieval, and execution with
    comprehensive validation and error handling.
    """
    
    def __init__(self, state_manager: Optional[StateManagerInterface] = None, 
                 tool_registry: Optional[ToolRegistryInterface] = None):
        """
        Initialize the workflow engine.
        
        Args:
            state_manager: Optional state manager instance
            tool_registry: Optional tool registry instance
        """
        self._workflows: Dict[str, WorkflowDefinition] = {}
        self._state_manager = state_manager or StateManager()
        self._tool_registry = tool_registry or ToolRegistry()
        
        # Log engine initialization
        execution_logger.log_system_event(
            "Workflow engine initialized",
            level=LogLevel.INFO,
            operation="engine_init",
            data={
                "state_manager_type": type(self._state_manager).__name__,
                "tool_registry_type": type(self._tool_registry).__name__
            }
        )
    
    def _validate_workflow_data(self, nodes: Dict[str, Any], edges: List[Dict[str, Any]]) -> None:
        """
        Validates workflow data before creating workflow definition.
        
        Args:
            nodes: Dictionary of node definitions
            edges: List of edge definitions
            
        Raises:
            WorkflowEngineError: If workflow data is invalid
        """
        if not nodes:
            raise WorkflowEngineError("Workflow must contain at least one node")
        
        if not isinstance(nodes, dict):
            raise WorkflowEngineError("Nodes must be provided as a dictionary")
        
        if not isinstance(edges, list):
            raise WorkflowEngineError("Edges must be provided as a list")
        
        # Validate node structure
        for node_id, node_data in nodes.items():
            if not isinstance(node_data, dict):
                raise WorkflowEngineError(f"Node '{node_id}' data must be a dictionary")
            
            # Check required fields
            required_fields = ['function_name']
            for field in required_fields:
                if field not in node_data:
                    raise WorkflowEngineError(f"Node '{node_id}' missing required field: {field}")
        
        # Validate edge structure
        for i, edge_data in enumerate(edges):
            if not isinstance(edge_data, dict):
                raise WorkflowEngineError(f"Edge {i} data must be a dictionary")
            
            # Check required fields
            required_fields = ['from_node', 'to_node']
            for field in required_fields:
                if field not in edge_data:
                    raise WorkflowEngineError(f"Edge {i} missing required field: {field}")
    
    def _create_workflow_definition(self, nodes: Dict[str, Any], edges: List[Dict[str, Any]]) -> WorkflowDefinition:
        """
        Creates a validated WorkflowDefinition from raw data.
        
        Args:
            nodes: Dictionary of node definitions
            edges: List of edge definitions
            
        Returns:
            Validated WorkflowDefinition instance
            
        Raises:
            WorkflowEngineError: If workflow definition is invalid
        """
        try:
            # Convert nodes to NodeDefinition objects
            node_definitions = {}
            for node_id, node_data in nodes.items():
                node_def = NodeDefinition(
                    id=node_id,
                    function_name=node_data['function_name'],
                    parameters=node_data.get('parameters', {}),
                    next_nodes=node_data.get('next_nodes', []),
                    loop_condition=node_data.get('loop_condition')
                )
                node_definitions[node_id] = node_def
            
            # Convert edges to EdgeDefinition objects
            edge_definitions = []
            for edge_data in edges:
                edge_def = EdgeDefinition(
                    from_node=edge_data['from_node'],
                    to_node=edge_data['to_node'],
                    condition=edge_data.get('condition')
                )
                edge_definitions.append(edge_def)
            
            # Determine entry point (first node if not specified)
            entry_point = list(node_definitions.keys())[0]
            
            # Generate unique workflow ID
            workflow_id = str(uuid.uuid4())
            
            # Create workflow definition
            workflow_def = WorkflowDefinition(
                id=workflow_id,
                nodes=node_definitions,
                edges=edge_definitions,
                entry_point=entry_point
            )
            
            return workflow_def
            
        except Exception as e:
            if isinstance(e, WorkflowEngineError):
                raise
            raise WorkflowEngineError(f"Failed to create workflow definition: {str(e)}")
    
    def create_workflow(self, nodes: Dict[str, Any], edges: List[Dict[str, Any]]) -> str:
        """
        Creates and stores a workflow, returns unique graph identifier.
        
        Args:
            nodes: Dictionary of node definitions by ID
            edges: List of edge definitions connecting nodes
            
        Returns:
            Unique workflow graph identifier
            
        Raises:
            WorkflowEngineError: If workflow creation fails
        """
        operation_id = f"create_workflow_{uuid.uuid4().hex[:8]}"
        execution_logger.start_operation(operation_id)
        
        try:
            # Log workflow creation start
            execution_logger.log_system_event(
                f"Starting workflow creation with {len(nodes)} nodes and {len(edges)} edges",
                level=LogLevel.INFO,
                operation="create_workflow",
                data={"nodes_count": len(nodes), "edges_count": len(edges)}
            )
            
            # Validate input data
            self._validate_workflow_data(nodes, edges)
            
            # Create workflow definition
            workflow_def = self._create_workflow_definition(nodes, edges)
            
            # Validate that all referenced tools exist
            for node in workflow_def.nodes.values():
                if not self._tool_registry.tool_exists(node.function_name):
                    error_msg = f"Tool '{node.function_name}' not found in registry for node '{node.id}'"
                    execution_logger.log_system_event(
                        error_msg,
                        level=LogLevel.ERROR,
                        operation="create_workflow",
                        data={"node_id": node.id, "tool_name": node.function_name}
                    )
                    raise WorkflowEngineError(error_msg)
            
            # Store the workflow
            self._workflows[workflow_def.id] = workflow_def
            
            # Log successful creation
            duration_ms = execution_logger.end_operation(operation_id)
            execution_logger.log_system_event(
                f"Workflow created successfully with ID: {workflow_def.id}",
                level=LogLevel.INFO,
                operation="create_workflow",
                data={
                    "workflow_id": workflow_def.id,
                    "entry_point": workflow_def.entry_point,
                    "duration_ms": duration_ms
                }
            )
            
            return workflow_def.id
            
        except Exception as e:
            # Log creation failure
            duration_ms = execution_logger.end_operation(operation_id)
            execution_logger.log_error(
                "Workflow creation failed",
                exception=e,
                category=LogCategory.WORKFLOW,
                operation="create_workflow",
                data={"duration_ms": duration_ms}
            )
            
            if isinstance(e, WorkflowEngineError):
                raise
            raise WorkflowEngineError(f"Failed to create workflow: {str(e)}")
    
    def get_workflow(self, graph_id: str) -> WorkflowDefinition:
        """
        Retrieves a workflow definition by ID.
        
        Args:
            graph_id: Unique workflow identifier
            
        Returns:
            WorkflowDefinition instance
            
        Raises:
            WorkflowEngineError: If workflow not found
        """
        if not graph_id or not isinstance(graph_id, str):
            raise WorkflowEngineError("Graph ID must be a non-empty string")
        
        graph_id = graph_id.strip()
        if not graph_id:
            raise WorkflowEngineError("Graph ID cannot be empty or whitespace")
        
        if graph_id not in self._workflows:
            raise WorkflowEngineError(f"Workflow '{graph_id}' not found")
        
        return self._workflows[graph_id]
    
    def list_workflows(self) -> List[str]:
        """
        Returns list of all workflow IDs.
        
        Returns:
            List of workflow identifiers
        """
        return list(self._workflows.keys())
    
    def _execute_node(self, node: NodeDefinition, state: Dict[str, Any], run_id: str) -> Dict[str, Any]:
        """
        Executes a single node and returns updated state.
        
        Args:
            node: Node definition to execute
            state: Current workflow state
            run_id: Unique run identifier for logging
            
        Returns:
            Updated state after node execution
            
        Raises:
            WorkflowEngineError: If node execution fails
        """
        operation_id = f"execute_node_{node.id}_{uuid.uuid4().hex[:8]}"
        execution_logger.start_operation(operation_id)
        
        try:
            # Log node execution start with enhanced logging
            detailed_log = execution_logger.log_node_execution(
                run_id=run_id,
                node_id=node.id,
                message=f"Starting execution of node '{node.id}' with function '{node.function_name}'",
                level=LogLevel.INFO,
                operation="node_execution_start",
                data={
                    "function_name": node.function_name,
                    "parameters": node.parameters,
                    "state_keys": list(state.keys())
                }
            )
            
            # Add to state manager log
            self._state_manager.add_log_entry(run_id, detailed_log.to_log_entry())
            
            # Get the tool function
            tool_function = self._tool_registry.get_tool(node.function_name)
            
            # Prepare function arguments
            # Combine current state with node parameters
            function_args = {**state, **node.parameters}
            
            # Execute the tool function
            result = tool_function(function_args)
            
            # Validate result is a dictionary (state update)
            if not isinstance(result, dict):
                error_msg = f"Node '{node.id}' function '{node.function_name}' must return a dictionary, got {type(result)}"
                raise WorkflowEngineError(error_msg)
            
            # Update state with result
            updated_state = {**state, **result}
            
            # Log successful execution with performance metrics
            duration_ms = execution_logger.end_operation(operation_id)
            detailed_log = execution_logger.log_node_execution(
                run_id=run_id,
                node_id=node.id,
                message=f"Successfully executed node '{node.id}'",
                level=LogLevel.INFO,
                operation="node_execution_complete",
                duration_ms=duration_ms,
                data={
                    "result_keys": list(result.keys()),
                    "state_size_before": len(state),
                    "state_size_after": len(updated_state),
                    "function_name": node.function_name
                }
            )
            
            # Add to state manager log
            self._state_manager.add_log_entry(run_id, detailed_log.to_log_entry())
            
            return updated_state
            
        except Exception as e:
            # Log execution error with enhanced details
            duration_ms = execution_logger.end_operation(operation_id)
            error_msg = f"Failed to execute node '{node.id}': {str(e)}"
            
            detailed_log = execution_logger.log_error(
                message=error_msg,
                exception=e,
                category=LogCategory.NODE_EXECUTION,
                run_id=run_id,
                node_id=node.id,
                operation="node_execution_failed",
                data={
                    "function_name": node.function_name,
                    "duration_ms": duration_ms,
                    "parameters": node.parameters
                }
            )
            
            # Add to state manager log
            self._state_manager.add_log_entry(run_id, detailed_log.to_log_entry())
            
            if isinstance(e, WorkflowEngineError):
                raise
            raise WorkflowEngineError(error_msg)
    
    def _evaluate_condition(self, condition: str, state: Dict[str, Any]) -> bool:
        """
        Evaluates a condition expression against the current state.
        
        Args:
            condition: Condition expression to evaluate
            state: Current workflow state
            
        Returns:
            Boolean result of condition evaluation
            
        Raises:
            WorkflowEngineError: If condition evaluation fails
        """
        if not condition or not condition.strip():
            return True  # Empty condition is always true
        
        try:
            # Simple condition evaluation using eval with restricted globals
            # In production, this should use a proper expression parser
            allowed_names = {
                'state': state,
                '__builtins__': {},
                # Add safe built-in functions
                'len': len,
                'str': str,
                'int': int,
                'float': float,
                'bool': bool,
                'min': min,
                'max': max,
            }
            
            # Simple condition evaluation - just provide state in the namespace
            # Don't try to transform the condition string, let Python handle it
            
            result = eval(condition, allowed_names)
            return bool(result)
            
        except Exception as e:
            raise WorkflowEngineError(f"Failed to evaluate condition '{condition}': {str(e)}")
    
    def _find_matching_edges(self, workflow: WorkflowDefinition, from_node_id: str, state: Dict[str, Any]) -> List[EdgeDefinition]:
        """
        Finds edges from a node that match current state conditions.
        
        Args:
            workflow: Workflow definition
            from_node_id: Source node ID
            state: Current workflow state
            
        Returns:
            List of matching edge definitions in evaluation order
        """
        matching_edges = []
        
        # Get all edges from the current node
        node_edges = [edge for edge in workflow.edges if edge.from_node == from_node_id]
        
        # Sort edges to ensure consistent evaluation order
        # Edges with conditions are evaluated first, then unconditional edges
        conditional_edges = [edge for edge in node_edges if edge.condition]
        unconditional_edges = [edge for edge in node_edges if not edge.condition]
        
        # Evaluate conditional edges in order
        for edge in conditional_edges:
            try:
                if self._evaluate_condition(edge.condition, state):
                    matching_edges.append(edge)
            except WorkflowEngineError:
                # Log condition evaluation failure but continue
                continue
        
        # Add unconditional edges
        matching_edges.extend(unconditional_edges)
        
        return matching_edges
    
    def _determine_next_node(self, workflow: WorkflowDefinition, current_node: NodeDefinition, 
                           state: Dict[str, Any], run_id: str) -> Optional[str]:
        """
        Determines the next node to execute based on branching logic.
        
        Args:
            workflow: Workflow definition
            current_node: Current node definition
            state: Current workflow state
            run_id: Run ID for logging
            
        Returns:
            Next node ID or None if workflow should end
        """
        try:
            # First check for edges with conditions
            matching_edges = self._find_matching_edges(workflow, current_node.id, state)
            
            if matching_edges:
                # Take the first matching edge
                next_edge = matching_edges[0]
                next_node_id = next_edge.to_node
                
                # Log branching decision
                log_entry = LogEntry(
                    node_id=current_node.id,
                    message=f"Following edge to node '{next_node_id}'" + 
                           (f" (condition: {next_edge.condition})" if next_edge.condition else " (unconditional)"),
                    level="info",
                    data={"next_node": next_node_id, "condition": next_edge.condition}
                )
                self._state_manager.add_log_entry(run_id, log_entry)
                
                return next_node_id
            
            # If no edges match, check next_nodes in node definition
            if current_node.next_nodes:
                # For multiple next_nodes without edges, take the first one
                # This is a fallback for simple sequential workflows
                next_node_id = current_node.next_nodes[0]
                
                log_entry = LogEntry(
                    node_id=current_node.id,
                    message=f"Following next_node to '{next_node_id}' (no matching edges)",
                    level="info",
                    data={"next_node": next_node_id}
                )
                self._state_manager.add_log_entry(run_id, log_entry)
                
                return next_node_id
            
            # No next nodes - workflow ends gracefully
            log_entry = LogEntry(
                node_id=current_node.id,
                message="No next nodes or matching conditions found - workflow ending gracefully",
                level="info",
                data={"termination_reason": "no_next_nodes"}
            )
            self._state_manager.add_log_entry(run_id, log_entry)
            
            return None
            
        except Exception as e:
            # Log routing error
            log_entry = LogEntry(
                node_id=current_node.id,
                message=f"Error determining next node: {str(e)}",
                level="error",
                data={"error_type": type(e).__name__}
            )
            self._state_manager.add_log_entry(run_id, log_entry)
            
            if isinstance(e, WorkflowEngineError):
                raise
            raise WorkflowEngineError(f"Failed to determine next node: {str(e)}")
    
    def _evaluate_loop_condition(self, node: NodeDefinition, state: Dict[str, Any], run_id: str) -> bool:
        """
        Evaluates a loop condition to determine if the node should repeat.
        
        Args:
            node: Node definition with loop condition
            state: Current workflow state
            run_id: Run ID for logging
            
        Returns:
            True if the loop should continue, False if it should exit
            
        Raises:
            WorkflowEngineError: If loop condition evaluation fails
        """
        if not node.loop_condition:
            return False  # No loop condition means no looping
        
        try:
            # Evaluate the loop condition using the same logic as branching conditions
            result = self._evaluate_condition(node.loop_condition, state)
            
            # Log loop condition evaluation
            log_entry = LogEntry(
                node_id=node.id,
                message=f"Loop condition '{node.loop_condition}' evaluated to {result}",
                level="debug",
                data={"condition": node.loop_condition, "result": result}
            )
            self._state_manager.add_log_entry(run_id, log_entry)
            
            return result
            
        except Exception as e:
            # Log loop condition error
            log_entry = LogEntry(
                node_id=node.id,
                message=f"Error evaluating loop condition '{node.loop_condition}': {str(e)}",
                level="error",
                data={"condition": node.loop_condition, "error_type": type(e).__name__}
            )
            self._state_manager.add_log_entry(run_id, log_entry)
            
            if isinstance(e, WorkflowEngineError):
                raise
            raise WorkflowEngineError(f"Failed to evaluate loop condition: {str(e)}")
    
    def execute_workflow(self, graph_id: str, initial_state: Dict[str, Any]) -> ExecutionResult:
        """
        Runs a workflow and returns execution result.
        
        Args:
            graph_id: Unique workflow identifier
            initial_state: Initial state for workflow execution
            
        Returns:
            ExecutionResult with final state and execution log
            
        Raises:
            WorkflowEngineError: If execution fails
        """
        try:
            # Get workflow definition
            workflow = self.get_workflow(graph_id)
            
            # Create execution run
            run_id = self._state_manager.create_run(graph_id, initial_state or {})
            
            # Update execution state to running
            self._state_manager.update_execution_state(run_id, status=ExecutionStatus.RUNNING)
            
            # Start execution from entry point
            current_node_id = workflow.entry_point
            current_state = initial_state or {}
            
            # Log workflow execution start with enhanced logging
            detailed_log = execution_logger.log_workflow_event(
                run_id=run_id,
                message=f"Starting workflow execution for graph '{graph_id}'",
                level=LogLevel.INFO,
                operation="workflow_execution_start",
                data={
                    "graph_id": graph_id,
                    "entry_point": current_node_id,
                    "initial_state_keys": list(current_state.keys()),
                    "initial_state_size": len(current_state)
                }
            )
            self._state_manager.add_log_entry(run_id, detailed_log.to_log_entry())
            
            # Execute nodes with loop handling and safeguards
            visited_nodes = set()
            node_visit_counts = {}  # Track how many times each node has been visited
            max_iterations = 1000  # Global iteration limit
            max_node_visits = 100  # Per-node visit limit
            iteration_count = 0
            
            while current_node_id and iteration_count < max_iterations:
                iteration_count += 1
                
                # Track node visits for loop detection
                node_visit_counts[current_node_id] = node_visit_counts.get(current_node_id, 0) + 1
                
                # Check for excessive node visits (potential infinite loop)
                if node_visit_counts[current_node_id] > max_node_visits:
                    raise WorkflowEngineError(
                        f"Node '{current_node_id}' has been visited {node_visit_counts[current_node_id]} times, "
                        f"exceeding maximum limit of {max_node_visits} (possible infinite loop)"
                    )
                
                visited_nodes.add(current_node_id)
                
                # Update current node in execution state
                self._state_manager.update_execution_state(run_id, current_node=current_node_id)
                
                # Get current node definition
                if current_node_id not in workflow.nodes:
                    raise WorkflowEngineError(f"Node '{current_node_id}' not found in workflow")
                
                current_node = workflow.nodes[current_node_id]
                
                # Execute the node
                current_state = self._execute_node(current_node, current_state, run_id)
                
                # Update state in state manager
                self._state_manager.update_state(run_id, current_state)
                
                # Check for loop condition before determining next node
                if current_node.loop_condition:
                    should_loop = self._evaluate_loop_condition(current_node, current_state, run_id)
                    if should_loop:
                        # Stay on the same node (loop back)
                        log_entry = LogEntry(
                            node_id=current_node.id,
                            message=f"Loop condition '{current_node.loop_condition}' is true, repeating node",
                            level="info",
                            data={"loop_condition": current_node.loop_condition, "visit_count": node_visit_counts[current_node_id]}
                        )
                        self._state_manager.add_log_entry(run_id, log_entry)
                        continue  # Skip to next iteration, staying on same node
                    else:
                        # Loop condition is false, exit loop
                        log_entry = LogEntry(
                            node_id=current_node.id,
                            message=f"Loop condition '{current_node.loop_condition}' is false, exiting loop",
                            level="info",
                            data={"loop_condition": current_node.loop_condition, "total_visits": node_visit_counts[current_node_id]}
                        )
                        self._state_manager.add_log_entry(run_id, log_entry)
                
                # Determine next node using branching logic
                current_node_id = self._determine_next_node(workflow, current_node, current_state, run_id)
            
            if iteration_count >= max_iterations:
                raise WorkflowEngineError("Workflow execution exceeded maximum iterations (possible infinite loop)")
            
            # Mark execution as completed
            self._state_manager.update_execution_state(
                run_id, 
                status=ExecutionStatus.COMPLETED,
                current_node=None
            )
            
            # Log workflow completion with enhanced metrics
            detailed_log = execution_logger.log_workflow_event(
                run_id=run_id,
                message=f"Workflow execution completed successfully",
                level=LogLevel.INFO,
                operation="workflow_execution_complete",
                data={
                    "final_state_keys": list(current_state.keys()),
                    "nodes_executed": len(visited_nodes),
                    "total_iterations": iteration_count,
                    "node_visit_counts": node_visit_counts,
                    "final_state_size": len(current_state)
                }
            )
            self._state_manager.add_log_entry(run_id, detailed_log.to_log_entry())
            
            # Get final execution state
            final_execution_state = self._state_manager.get_execution_state(run_id)
            
            return ExecutionResult(
                run_id=run_id,
                final_state=current_state,
                execution_log=final_execution_state.execution_log,
                status=ExecutionStatus.COMPLETED
            )
            
        except Exception as e:
            # Handle execution failure
            try:
                if 'run_id' in locals():
                    self._state_manager.update_execution_state(run_id, status=ExecutionStatus.FAILED)
                    
                    # Log failure with enhanced error details
                    detailed_log = execution_logger.log_error(
                        message=f"Workflow execution failed: {str(e)}",
                        exception=e,
                        category=LogCategory.WORKFLOW,
                        run_id=run_id,
                        operation="workflow_execution_failed",
                        data={
                            "graph_id": graph_id,
                            "current_node": locals().get('current_node_id'),
                            "iterations_completed": locals().get('iteration_count', 0),
                            "nodes_visited": len(locals().get('visited_nodes', set()))
                        }
                    )
                    self._state_manager.add_log_entry(run_id, detailed_log.to_log_entry())
                    
                    # Get execution state for partial results
                    execution_state = self._state_manager.get_execution_state(run_id)
                    
                    return ExecutionResult(
                        run_id=run_id,
                        final_state=execution_state.state,
                        execution_log=execution_state.execution_log,
                        status=ExecutionStatus.FAILED
                    )
            except:
                pass  # Ignore errors in error handling
            
            if isinstance(e, WorkflowEngineError):
                raise
            raise WorkflowEngineError(f"Workflow execution failed: {str(e)}")
    
    def get_execution_state(self, run_id: str) -> ExecutionState:
        """
        Returns current execution state for a run.
        
        Args:
            run_id: Unique run identifier
            
        Returns:
            Current ExecutionState
            
        Raises:
            StateNotFoundError: If run not found
        """
        try:
            return self._state_manager.get_execution_state(run_id)
        except Exception as e:
            if isinstance(e, StateNotFoundError):
                raise
            raise WorkflowEngineError(f"Failed to get execution state: {str(e)}")
    
    def get_execution_summary(self, run_id: str) -> Dict[str, Any]:
        """
        Returns execution summary with detailed analytics.
        
        Args:
            run_id: Unique run identifier
            
        Returns:
            Dictionary with execution summary and analytics
            
        Raises:
            StateNotFoundError: If run not found
        """
        try:
            execution_state = self._state_manager.get_execution_state(run_id)
            return execution_logger.create_execution_summary(run_id, execution_state.execution_log)
        except Exception as e:
            if isinstance(e, StateNotFoundError):
                raise
            raise WorkflowEngineError(f"Failed to get execution summary: {str(e)}")