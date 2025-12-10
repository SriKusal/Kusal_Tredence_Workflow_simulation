"""
Workflow manager for registering and executing predefined workflows.
"""
from typing import Dict, Any, List, Optional
from app.core.workflow_engine import WorkflowEngine
from app.core.exceptions import WorkflowEngineError
from app.workflows.code_review import create_code_review_workflow, get_code_review_workflow_info


class WorkflowManager:
    """
    Manages predefined workflows and provides easy access to common workflow patterns.
    
    This class handles registration of predefined workflows and provides
    convenience methods for executing them with proper state management.
    """
    
    def __init__(self, workflow_engine: WorkflowEngine):
        """
        Initialize the workflow manager.
        
        Args:
            workflow_engine: The workflow engine instance to use for execution
        """
        self._engine = workflow_engine
        self._registered_workflows: Dict[str, str] = {}  # name -> graph_id mapping
        self._workflow_info: Dict[str, Dict[str, Any]] = {}  # name -> info mapping
    
    def register_predefined_workflows(self) -> None:
        """
        Register all predefined workflows with the engine.
        
        This method registers common workflow patterns that can be easily
        executed without manual workflow definition.
        
        Raises:
            WorkflowEngineError: If workflow registration fails
        """
        try:
            # Register code review workflow
            self.register_code_review_workflow()
            
        except Exception as e:
            raise WorkflowEngineError(f"Failed to register predefined workflows: {str(e)}")
    
    def register_code_review_workflow(self) -> str:
        """
        Register the code review workflow.
        
        Returns:
            Graph ID of the registered workflow
            
        Raises:
            WorkflowEngineError: If registration fails
        """
        try:
            # Get workflow definition
            workflow_def = create_code_review_workflow()
            
            # Create workflow in engine
            graph_id = self._engine.create_workflow(
                nodes=workflow_def["nodes"],
                edges=workflow_def["edges"]
            )
            
            # Store registration info
            workflow_name = "code_review"
            self._registered_workflows[workflow_name] = graph_id
            self._workflow_info[workflow_name] = get_code_review_workflow_info()
            
            return graph_id
            
        except Exception as e:
            raise WorkflowEngineError(f"Failed to register code review workflow: {str(e)}")
    
    def execute_code_review(self, code: str, **kwargs) -> Dict[str, Any]:
        """
        Execute the code review workflow on provided code.
        
        Args:
            code: Source code string to analyze
            **kwargs: Additional parameters for the workflow
            
        Returns:
            Dictionary containing execution results with analysis data
            
        Raises:
            WorkflowEngineError: If workflow execution fails
        """
        if "code_review" not in self._registered_workflows:
            raise WorkflowEngineError("Code review workflow not registered")
        
        if not isinstance(code, str):
            raise WorkflowEngineError("Code must be a string")
        
        if not code.strip():
            raise WorkflowEngineError("Code cannot be empty")
        
        try:
            # Prepare initial state
            initial_state = {
                "code": code,
                **kwargs  # Allow additional parameters
            }
            
            # Execute workflow
            graph_id = self._registered_workflows["code_review"]
            result = self._engine.execute_workflow(graph_id, initial_state)
            
            return {
                "run_id": result.run_id,
                "status": result.status.value,
                "analysis_results": result.final_state,
                "execution_log": [
                    {
                        "timestamp": entry.timestamp.isoformat(),
                        "node_id": entry.node_id,
                        "message": entry.message,
                        "level": entry.level,
                        "data": entry.data
                    }
                    for entry in result.execution_log
                ]
            }
            
        except Exception as e:
            if isinstance(e, WorkflowEngineError):
                raise
            raise WorkflowEngineError(f"Code review execution failed: {str(e)}")
    
    def list_registered_workflows(self) -> List[Dict[str, Any]]:
        """
        Get list of all registered workflows with their information.
        
        Returns:
            List of workflow information dictionaries
        """
        workflows = []
        
        for name, graph_id in self._registered_workflows.items():
            info = self._workflow_info.get(name, {})
            workflows.append({
                "name": name,
                "graph_id": graph_id,
                "description": info.get("description", ""),
                "entry_point": info.get("entry_point", ""),
                "required_input": info.get("required_input", {}),
                "output_keys": info.get("output_keys", [])
            })
        
        return workflows
    
    def get_workflow_info(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a registered workflow.
        
        Args:
            name: Name of the workflow
            
        Returns:
            Workflow information dictionary or None if not found
        """
        if name not in self._workflow_info:
            return None
        
        info = self._workflow_info[name].copy()
        info["graph_id"] = self._registered_workflows.get(name)
        return info
    
    def is_workflow_registered(self, name: str) -> bool:
        """
        Check if a workflow is registered.
        
        Args:
            name: Name of the workflow to check
            
        Returns:
            True if workflow is registered, False otherwise
        """
        return name in self._registered_workflows