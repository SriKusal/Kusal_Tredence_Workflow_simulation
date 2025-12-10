"""
FastAPI endpoints for workflow graph operations.
"""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, status, Request
from pydantic import BaseModel, Field, field_validator
from app.core.exceptions import WorkflowEngineError
from app.models.workflow import ExecutionResult, LogEntry, ExecutionState
from app.core.exceptions import StateNotFoundError
from app.core.error_handler import ErrorHandler


class CreateWorkflowRequest(BaseModel):
    """Request model for workflow creation."""
    nodes: Dict[str, Any] = Field(..., min_length=1, description="Dictionary of node definitions by ID")
    edges: List[Dict[str, Any]] = Field(default_factory=list, description="List of edge definitions")
    
    @field_validator('nodes')
    @classmethod
    def validate_nodes(cls, v):
        if not v:
            raise ValueError('Nodes dictionary cannot be empty')
        return v


class CreateWorkflowResponse(BaseModel):
    """Response model for workflow creation."""
    graph_id: str = Field(..., description="Unique workflow identifier")
    message: str = Field(..., description="Success message")


class RunWorkflowRequest(BaseModel):
    """Request model for workflow execution."""
    graph_id: str = Field(..., min_length=1, description="Unique workflow identifier")
    initial_state: Dict[str, Any] = Field(default_factory=dict, description="Initial state for workflow execution")
    
    @field_validator('graph_id')
    @classmethod
    def validate_graph_id(cls, v):
        if not v or not v.strip():
            raise ValueError('Graph ID cannot be empty or whitespace')
        return v.strip()


class RunWorkflowResponse(BaseModel):
    """Response model for workflow execution."""
    run_id: str = Field(..., description="Unique run identifier")
    final_state: Dict[str, Any] = Field(..., description="Final workflow state")
    execution_log: List[LogEntry] = Field(..., description="Complete execution log")
    status: str = Field(..., description="Final execution status")
    message: str = Field(..., description="Execution result message")


class StateResponse(BaseModel):
    """Response model for execution state monitoring."""
    run_id: str = Field(..., description="Unique run identifier")
    graph_id: str = Field(..., description="Workflow graph identifier")
    current_node: Optional[str] = Field(None, description="Currently executing node ID")
    state: Dict[str, Any] = Field(..., description="Current workflow state")
    status: str = Field(..., description="Execution status")
    execution_log: List[LogEntry] = Field(..., description="Execution log entries")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")
    message: str = Field(..., description="Status message")


class ExecutionSummaryResponse(BaseModel):
    """Response model for execution summary analytics."""
    run_id: str = Field(..., description="Unique run identifier")
    summary: Dict[str, Any] = Field(..., description="Execution summary and analytics")
    message: str = Field(..., description="Response message")


def create_graph_router(workflow_engine, workflow_manager=None):
    """
    Creates and returns the graph router with workflow engine dependency.
    
    Args:
        workflow_engine: WorkflowEngine instance
        workflow_manager: Optional WorkflowManager instance for predefined workflows
        
    Returns:
        FastAPI router with graph endpoints
    """
    router = APIRouter(prefix="/graph", tags=["graph"])
    
    def get_request_id(request: Request) -> Optional[str]:
        """Extract request ID from request state if available."""
        return getattr(request.state, 'request_id', None)
    
    @router.post("/create", 
                 response_model=CreateWorkflowResponse,
                 status_code=status.HTTP_201_CREATED,
                 summary="Create a new workflow",
                 description="Creates a new workflow with the provided nodes and edges")
    async def create_workflow(request_body: CreateWorkflowRequest, request: Request):
        """
        Create a new workflow graph.
        
        Creates a workflow from the provided node and edge definitions,
        validates the structure, and returns a unique graph identifier.
        
        Args:
            request_body: Workflow creation request with nodes and edges
            request: FastAPI request object for error context
            
        Returns:
            CreateWorkflowResponse with graph_id and success message
            
        Raises:
            HTTPException: Structured error response for any failures
        """
        request_id = get_request_id(request)
        
        try:
            # Create the workflow using the engine
            graph_id = workflow_engine.create_workflow(
                nodes=request_body.nodes,
                edges=request_body.edges
            )
            
            return CreateWorkflowResponse(
                graph_id=graph_id,
                message=f"Workflow created successfully with ID: {graph_id}"
            )
            
        except Exception as e:
            # Use structured error handler for all exceptions
            additional_context = {
                "operation": "create_workflow",
                "nodes_count": len(request_body.nodes) if request_body.nodes else 0,
                "edges_count": len(request_body.edges) if request_body.edges else 0
            }
            raise ErrorHandler.create_http_exception(e, request_id, additional_context)
    
    @router.post("/run",
                 response_model=RunWorkflowResponse,
                 status_code=status.HTTP_200_OK,
                 summary="Execute a workflow",
                 description="Executes a workflow with the provided initial state and returns execution results")
    async def run_workflow(request_body: RunWorkflowRequest, request: Request):
        """
        Execute a workflow graph.
        
        Executes a workflow with the provided initial state, orchestrates
        the execution, and returns the final state with execution log.
        
        Args:
            request_body: Workflow execution request with graph_id and initial_state
            request: FastAPI request object for error context
            
        Returns:
            RunWorkflowResponse with execution results and log
            
        Raises:
            HTTPException: Structured error response for any failures
        """
        request_id = get_request_id(request)
        
        try:
            # Execute the workflow using the engine
            execution_result = workflow_engine.execute_workflow(
                graph_id=request_body.graph_id,
                initial_state=request_body.initial_state
            )
            
            # Determine success message based on status
            if execution_result.status.value == "completed":
                message = f"Workflow executed successfully. Run ID: {execution_result.run_id}"
            elif execution_result.status.value == "failed":
                message = f"Workflow execution failed. Run ID: {execution_result.run_id}"
            else:
                message = f"Workflow execution finished with status: {execution_result.status.value}. Run ID: {execution_result.run_id}"
            
            return RunWorkflowResponse(
                run_id=execution_result.run_id,
                final_state=execution_result.final_state,
                execution_log=execution_result.execution_log,
                status=execution_result.status.value,
                message=message
            )
            
        except Exception as e:
            # Use structured error handler with execution context
            raise ErrorHandler.handle_workflow_error(
                workflow_id=request_body.graph_id,
                operation="execute_workflow",
                exception=e,
                request_id=request_id
            )
    
    @router.get("/state/{run_id}",
                response_model=StateResponse,
                status_code=status.HTTP_200_OK,
                summary="Get workflow execution state",
                description="Retrieves the current execution state and progress for a workflow run")
    async def get_execution_state(run_id: str, request: Request):
        """
        Get current execution state for a workflow run.
        
        Retrieves the current execution state, including progress information,
        current node, state data, and execution log for monitoring purposes.
        
        Args:
            run_id: Unique run identifier
            request: FastAPI request object for error context
            
        Returns:
            StateResponse with current execution state and progress
            
        Raises:
            HTTPException: Structured error response for any failures
        """
        request_id = get_request_id(request)
        
        # Validate run_id parameter first
        if not run_id or not run_id.strip():
            validation_error = ValueError("Run ID cannot be empty or whitespace")
            raise ErrorHandler.handle_validation_error(
                field_name="run_id",
                field_value=run_id,
                validation_message="Run ID cannot be empty or whitespace",
                request_id=request_id
            )
        
        run_id = run_id.strip()
        
        try:
            # Get execution state from the engine
            execution_state = workflow_engine.get_execution_state(run_id)
            
            # Determine status message based on execution status
            status_messages = {
                "pending": f"Workflow run {run_id} is pending execution",
                "running": f"Workflow run {run_id} is currently running" + 
                          (f" (current node: {execution_state.current_node})" if execution_state.current_node else ""),
                "completed": f"Workflow run {run_id} completed successfully",
                "failed": f"Workflow run {run_id} failed during execution",
                "cancelled": f"Workflow run {run_id} was cancelled"
            }
            
            message = status_messages.get(execution_state.status.value, 
                                        f"Workflow run {run_id} has status: {execution_state.status.value}")
            
            return StateResponse(
                run_id=execution_state.run_id,
                graph_id=execution_state.graph_id,
                current_node=execution_state.current_node,
                state=execution_state.state,
                status=execution_state.status.value,
                execution_log=execution_state.execution_log,
                created_at=execution_state.created_at.isoformat(),
                updated_at=execution_state.updated_at.isoformat(),
                message=message
            )
            
        except Exception as e:
            # Use structured error handler with state context
            raise ErrorHandler.handle_state_error(
                run_id=run_id,
                operation="get_execution_state",
                exception=e,
                request_id=request_id
            )
    
    @router.get("/summary/{run_id}",
                response_model=ExecutionSummaryResponse,
                status_code=status.HTTP_200_OK,
                summary="Get workflow execution summary",
                description="Retrieves detailed execution summary with analytics and performance metrics")
    async def get_execution_summary(run_id: str, request: Request):
        """
        Get detailed execution summary for a workflow run.
        
        Provides comprehensive analytics including performance metrics,
        error analysis, and execution timeline for debugging and monitoring.
        
        Args:
            run_id: Unique run identifier
            request: FastAPI request object for error context
            
        Returns:
            ExecutionSummaryResponse with detailed analytics
            
        Raises:
            HTTPException: Structured error response for any failures
        """
        request_id = get_request_id(request)
        
        # Validate run_id parameter first
        if not run_id or not run_id.strip():
            validation_error = ValueError("Run ID cannot be empty or whitespace")
            raise ErrorHandler.handle_validation_error(
                field_name="run_id",
                field_value=run_id,
                validation_message="Run ID cannot be empty or whitespace",
                request_id=request_id
            )
        
        run_id = run_id.strip()
        
        try:
            # Get execution summary from the engine
            summary = workflow_engine.get_execution_summary(run_id)
            
            return ExecutionSummaryResponse(
                run_id=run_id,
                summary=summary,
                message=f"Execution summary retrieved for run {run_id}"
            )
            
        except Exception as e:
            # Use structured error handler with summary context
            raise ErrorHandler.handle_state_error(
                run_id=run_id,
                operation="get_execution_summary",
                exception=e,
                request_id=request_id
            )
    
    # Add code review workflow endpoints if workflow manager is available
    if workflow_manager:
        
        class CodeReviewRequest(BaseModel):
            """Request model for code review workflow."""
            code: str = Field(..., min_length=1, description="Source code to analyze")
            
            @field_validator('code')
            @classmethod
            def validate_code(cls, v):
                if not v or not v.strip():
                    raise ValueError('Code cannot be empty or whitespace')
                return v
        
        class CodeReviewResponse(BaseModel):
            """Response model for code review workflow."""
            run_id: str = Field(..., description="Unique run identifier")
            status: str = Field(..., description="Execution status")
            analysis_results: Dict[str, Any] = Field(..., description="Code analysis results")
            execution_log: List[Dict[str, Any]] = Field(..., description="Execution log")
            message: str = Field(..., description="Result message")
        
        class WorkflowListResponse(BaseModel):
            """Response model for listing registered workflows."""
            workflows: List[Dict[str, Any]] = Field(..., description="List of registered workflows")
            message: str = Field(..., description="Response message")
        
        @router.post("/code-review",
                     response_model=CodeReviewResponse,
                     status_code=status.HTTP_200_OK,
                     summary="Execute code review workflow",
                     description="Analyzes code through the complete code review workflow with quality-based iteration")
        async def execute_code_review(request_body: CodeReviewRequest, request: Request):
            """
            Execute the code review workflow on provided code.
            
            Runs the complete code review process including function extraction,
            complexity analysis, issue detection, and improvement suggestions.
            The workflow loops until quality standards are met.
            
            Args:
                request_body: Code review request with source code
                request: FastAPI request object for error context
                
            Returns:
                CodeReviewResponse with analysis results and execution details
                
            Raises:
                HTTPException: Structured error response for any failures
            """
            request_id = get_request_id(request)
            
            try:
                # Execute code review workflow
                result = workflow_manager.execute_code_review(request_body.code)
                
                # Determine message based on status
                if result["status"] == "completed":
                    quality_score = result["analysis_results"].get("quality_score", 0)
                    message = f"Code review completed successfully. Quality score: {quality_score}/10"
                else:
                    message = f"Code review finished with status: {result['status']}"
                
                return CodeReviewResponse(
                    run_id=result["run_id"],
                    status=result["status"],
                    analysis_results=result["analysis_results"],
                    execution_log=result["execution_log"],
                    message=message
                )
                
            except Exception as e:
                # Use structured error handler with code review context
                additional_context = {
                    "operation": "code_review",
                    "code_length": len(request_body.code) if request_body.code else 0
                }
                raise ErrorHandler.create_http_exception(e, request_id, additional_context)
        
        @router.get("/workflows",
                    response_model=WorkflowListResponse,
                    status_code=status.HTTP_200_OK,
                    summary="List registered workflows",
                    description="Returns a list of all registered predefined workflows")
        async def list_workflows():
            """
            List all registered predefined workflows.
            
            Returns information about all workflows that have been registered
            with the workflow manager, including their descriptions and requirements.
            
            Returns:
                WorkflowListResponse with list of registered workflows
            """
            try:
                workflows = workflow_manager.list_registered_workflows()
                
                return WorkflowListResponse(
                    workflows=workflows,
                    message=f"Found {len(workflows)} registered workflows"
                )
                
            except Exception as e:
                # Use structured error handler
                additional_context = {"operation": "list_workflows"}
                raise ErrorHandler.create_http_exception(e, None, additional_context)
    
    return router