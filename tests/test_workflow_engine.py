"""
Tests for the WorkflowEngine implementation.
"""
import pytest
from app.core.workflow_engine import WorkflowEngine
from app.core.tool_registry import create_default_registry
from app.core.exceptions import WorkflowEngineError


class TestWorkflowEngine:
    """Test cases for WorkflowEngine class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.tool_registry = create_default_registry()
        self.engine = WorkflowEngine(tool_registry=self.tool_registry)
    
    def test_create_workflow_success(self):
        """Test successful workflow creation."""
        nodes = {
            "start": {
                "function_name": "extract_functions",
                "parameters": {"code": "def test(): pass"},
                "next_nodes": ["end"]
            },
            "end": {
                "function_name": "check_complexity",
                "parameters": {}
            }
        }
        edges = [
            {"from_node": "start", "to_node": "end"}
        ]
        
        graph_id = self.engine.create_workflow(nodes, edges)
        
        assert isinstance(graph_id, str)
        assert len(graph_id) > 0
        assert graph_id in self.engine.list_workflows()
    
    def test_create_workflow_empty_nodes(self):
        """Test workflow creation with empty nodes."""
        with pytest.raises(WorkflowEngineError, match="must contain at least one node"):
            self.engine.create_workflow({}, [])
    
    def test_create_workflow_invalid_tool(self):
        """Test workflow creation with non-existent tool."""
        nodes = {
            "start": {
                "function_name": "non_existent_tool",
                "parameters": {}
            }
        }
        edges = []
        
        with pytest.raises(WorkflowEngineError, match="Tool 'non_existent_tool' not found"):
            self.engine.create_workflow(nodes, edges)
    
    def test_get_workflow_success(self):
        """Test successful workflow retrieval."""
        nodes = {
            "start": {
                "function_name": "extract_functions",
                "parameters": {}
            }
        }
        edges = []
        
        graph_id = self.engine.create_workflow(nodes, edges)
        workflow = self.engine.get_workflow(graph_id)
        
        assert workflow.id == graph_id
        assert len(workflow.nodes) == 1
        assert "start" in workflow.nodes
    
    def test_get_workflow_not_found(self):
        """Test workflow retrieval with invalid ID."""
        with pytest.raises(WorkflowEngineError, match="Workflow 'invalid' not found"):
            self.engine.get_workflow("invalid")
    
    def test_list_workflows(self):
        """Test workflow listing."""
        assert self.engine.list_workflows() == []
        
        nodes = {"start": {"function_name": "extract_functions"}}
        graph_id = self.engine.create_workflow(nodes, [])
        
        workflows = self.engine.list_workflows()
        assert len(workflows) == 1
        assert graph_id in workflows
    
    def test_execute_workflow_single_node(self):
        """Test workflow execution with single node."""
        nodes = {
            "start": {
                "function_name": "extract_functions",
                "parameters": {"code": "def test(): pass"}
            }
        }
        edges = []
        
        graph_id = self.engine.create_workflow(nodes, edges)
        initial_state = {"input": "test"}
        
        result = self.engine.execute_workflow(graph_id, initial_state)
        
        assert result.run_id is not None
        assert result.status.value == "completed"
        assert isinstance(result.final_state, dict)
        assert len(result.execution_log) > 0
    
    def test_execute_workflow_multiple_nodes(self):
        """Test workflow execution with multiple nodes."""
        nodes = {
            "start": {
                "function_name": "extract_functions",
                "parameters": {"code": "def test(): pass"},
                "next_nodes": ["end"]
            },
            "end": {
                "function_name": "check_complexity",
                "parameters": {}
            }
        }
        edges = [
            {"from_node": "start", "to_node": "end"}
        ]
        
        graph_id = self.engine.create_workflow(nodes, edges)
        initial_state = {"input": "test"}
        
        result = self.engine.execute_workflow(graph_id, initial_state)
        
        assert result.run_id is not None
        assert result.status.value == "completed"
        assert isinstance(result.final_state, dict)
        assert len(result.execution_log) > 0
    
    def test_get_execution_state(self):
        """Test getting execution state."""
        nodes = {
            "start": {
                "function_name": "extract_functions",
                "parameters": {"code": "def test(): pass"}
            }
        }
        edges = []
        
        graph_id = self.engine.create_workflow(nodes, edges)
        result = self.engine.execute_workflow(graph_id, {})
        
        execution_state = self.engine.get_execution_state(result.run_id)
        
        assert execution_state.run_id == result.run_id
        assert execution_state.graph_id == graph_id
        assert execution_state.status.value == "completed"
    
    def test_execute_workflow_with_branching(self):
        """Test workflow execution with conditional branching."""
        nodes = {
            "start": {
                "function_name": "extract_functions",
                "parameters": {"code": "def test(): pass"},
                "next_nodes": ["branch1", "branch2"]
            },
            "branch1": {
                "function_name": "check_complexity",
                "parameters": {}
            },
            "branch2": {
                "function_name": "detect_issues",
                "parameters": {}
            }
        }
        edges = [
            {"from_node": "start", "to_node": "branch1", "condition": "state['functions'] and len(state['functions']) > 0"},
            {"from_node": "start", "to_node": "branch2"}  # Default path
        ]
        
        graph_id = self.engine.create_workflow(nodes, edges)
        initial_state = {"input": "test"}
        
        result = self.engine.execute_workflow(graph_id, initial_state)
        
        assert result.run_id is not None
        assert result.status.value == "completed"
        assert isinstance(result.final_state, dict)
        
        # Check that branching occurred (should go to branch1 since extract_functions returns functions)
        log_messages = [entry.message for entry in result.execution_log]
        branch_messages = [msg for msg in log_messages if "Following edge to node" in msg]
        assert len(branch_messages) > 0
    
    def test_execute_workflow_default_path(self):
        """Test workflow execution taking default path when no conditions match."""
        nodes = {
            "start": {
                "function_name": "extract_functions",
                "parameters": {"code": "# no functions"},
                "next_nodes": ["default"]
            },
            "condition_node": {
                "function_name": "check_complexity",
                "parameters": {}
            },
            "default": {
                "function_name": "detect_issues",
                "parameters": {}
            }
        }
        edges = [
            {"from_node": "start", "to_node": "condition_node", "condition": "False"},  # Never matches
            {"from_node": "start", "to_node": "default"}  # Default path
        ]
        
        graph_id = self.engine.create_workflow(nodes, edges)
        initial_state = {"input": "test"}
        
        result = self.engine.execute_workflow(graph_id, initial_state)
        
        assert result.run_id is not None
        assert result.status.value == "completed"
    def test_execute_workflow_with_loop(self):
        """Test workflow execution with loop condition."""
        # First create a simple tool that increments counter
        def increment_counter(state):
            counter = state.get('counter', 0)
            return {'counter': counter + 1}
        
        self.tool_registry.register_tool('increment_counter', increment_counter)
        
        nodes = {
            "loop_node": {
                "function_name": "increment_counter",
                "parameters": {},
                "loop_condition": "state.get('counter', 0) < 3",
                "next_nodes": ["end"]
            },
            "end": {
                "function_name": "check_complexity",
                "parameters": {}
            }
        }
        edges = [
            {"from_node": "loop_node", "to_node": "end"}
        ]
        
        graph_id = self.engine.create_workflow(nodes, edges)
        initial_state = {"counter": 0}
        
        result = self.engine.execute_workflow(graph_id, initial_state)
        
        assert result.run_id is not None
        
        # Debug: print execution log if failed
        if result.status.value == "failed":
            for entry in result.execution_log:
                if entry.level == "error":
                    print(f"Error: {entry.message}")
        
        assert result.status.value == "completed"
        
        # Check that counter was incremented multiple times
        assert result.final_state.get('counter', 0) >= 3
        
        # Check that loop executed multiple times
        log_messages = [entry.message for entry in result.execution_log]
        loop_messages = [msg for msg in log_messages if "Loop condition" in msg and "is true" in msg]
        assert len(loop_messages) >= 2  # Should loop at least a couple times
    
    def test_execute_workflow_infinite_loop_prevention(self):
        """Test that infinite loops are prevented."""
        nodes = {
            "infinite_loop": {
                "function_name": "extract_functions",
                "parameters": {"code": "def test(): pass"},
                "loop_condition": "True",  # Always true - infinite loop
                "next_nodes": []
            }
        }
        edges = []
        
        graph_id = self.engine.create_workflow(nodes, edges)
        initial_state = {}
        
        result = self.engine.execute_workflow(graph_id, initial_state)
        
        # Should return failed status due to infinite loop prevention
        assert result.status.value == "failed"
        
        # Check that the error message mentions exceeding maximum limit
        error_messages = [entry.message for entry in result.execution_log if entry.level == "error"]
        assert any("exceeding maximum limit" in msg for msg in error_messages)
    
    def test_execute_workflow_no_matching_conditions_graceful_termination(self):
        """Test workflow graceful termination when no branch conditions match and no default path."""
        nodes = {
            "start": {
                "function_name": "extract_functions",
                "parameters": {"code": "def test(): pass"}
            },
            "unreachable": {
                "function_name": "check_complexity",
                "parameters": {}
            }
        }
        edges = [
            {"from_node": "start", "to_node": "unreachable", "condition": "False"}  # Never matches
        ]
        
        graph_id = self.engine.create_workflow(nodes, edges)
        initial_state = {"input": "test"}
        
        result = self.engine.execute_workflow(graph_id, initial_state)
        
        assert result.run_id is not None
        assert result.status.value == "completed"
        
        # Check that workflow ended gracefully
        log_messages = [entry.message for entry in result.execution_log]
        graceful_termination = any("workflow ending gracefully" in msg for msg in log_messages)
        assert graceful_termination
        
        # Verify unreachable node was never executed
        executed_nodes = [entry.node_id for entry in result.execution_log if "Starting execution" in entry.message]
        assert "unreachable" not in executed_nodes
        assert "start" in executed_nodes