"""
FastAPI main application entry point for the workflow engine.
"""
from fastapi import FastAPI
from app.core.workflow_engine import WorkflowEngine
from app.core.tool_registry import create_default_registry
from app.core.workflow_manager import WorkflowManager
from app.api.graph import create_graph_router

app = FastAPI(
    title="Workflow Engine API",
    description="A minimal workflow/graph engine for defining, executing, and monitoring processing workflows",
    version="1.0.0"
)

# Initialize the workflow engine with default tools
tool_registry = create_default_registry()
workflow_engine = WorkflowEngine(tool_registry=tool_registry)

# Initialize workflow manager and register predefined workflows
workflow_manager = WorkflowManager(workflow_engine)
workflow_manager.register_predefined_workflows()

# Include API routers
graph_router = create_graph_router(workflow_engine, workflow_manager)
app.include_router(graph_router)

@app.get("/")
async def root():
    return {"message": "Workflow Engine API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}