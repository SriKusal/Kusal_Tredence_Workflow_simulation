"""
Basic tests to verify project setup and imports.
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.models.workflow import WorkflowDefinition, NodeDefinition, EdgeDefinition
from app.core.interfaces import WorkflowEngineInterface, StateManagerInterface, ToolRegistryInterface
from app.core.state_manager import StateManager


def test_fastapi_app_creation():
    """Test that FastAPI app can be created."""
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Workflow Engine API"}


def test_health_endpoint():
    """Test health check endpoint."""
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_workflow_models_import():
    """Test that workflow models can be imported and instantiated."""
    node = NodeDefinition(id="test_node", function_name="test_function")
    assert node.id == "test_node"
    assert node.function_name == "test_function"
    assert node.parameters == {}
    assert node.next_nodes == []
    
    edge = EdgeDefinition(from_node="node1", to_node="node2")
    assert edge.from_node == "node1"
    assert edge.to_node == "node2"
    assert edge.condition is None


def test_interfaces_import():
    """Test that core interfaces can be imported."""
    # These should import without error
    assert WorkflowEngineInterface is not None
    assert StateManagerInterface is not None
    assert ToolRegistryInterface is not None


def test_state_manager_creation():
    """Test that StateManager can be created and implements the interface."""
    state_manager = StateManager()
    assert isinstance(state_manager, StateManagerInterface)
    
    # Test basic functionality
    run_id = state_manager.create_run("test-graph", {"initial": "state"})
    assert run_id is not None
    assert len(run_id) > 0
    
    # Test state retrieval
    state = state_manager.get_state(run_id)
    assert state == {"initial": "state"}
    
    # Test state update
    state_manager.update_state(run_id, {"updated": "value"})
    updated_state = state_manager.get_state(run_id)
    assert updated_state == {"initial": "state", "updated": "value"}


def test_workflow_definition_validation():
    """Test workflow definition validation."""
    nodes = {
        "start": NodeDefinition(id="start", function_name="start_func", next_nodes=["end"]),
        "end": NodeDefinition(id="end", function_name="end_func")
    }
    edges = [EdgeDefinition(from_node="start", to_node="end")]
    
    workflow = WorkflowDefinition(
        id="test_workflow",
        nodes=nodes,
        edges=edges,
        entry_point="start"
    )
    
    assert workflow.id == "test_workflow"
    assert len(workflow.nodes) == 2
    assert len(workflow.edges) == 1
    assert workflow.entry_point == "start"