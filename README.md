# Workflow Engine

A minimal workflow/graph engine for defining, executing, and monitoring processing workflows.

## Project Structure

```
workflow-engine/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry point
│   ├── api/                 # API endpoints and routers
│   │   └── __init__.py
│   ├── core/                # Core workflow engine components
│   │   ├── __init__.py
│   │   ├── interfaces.py    # Abstract base classes and interfaces
│   │   ├── exceptions.py    # Custom exceptions
│   │   └── config.py        # Configuration settings
│   └── models/              # Data models
│       ├── __init__.py
│       └── workflow.py      # Pydantic models for workflows
├── tests/                   # Test package
│   ├── __init__.py
│   └── test_setup.py        # Basic setup tests
├── requirements.txt         # Python dependencies
├── pyproject.toml          # Project configuration
└── README.md               # This file
```

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
uvicorn app.main:app --reload
```

3. Run tests:
```bash
pytest
```

## API Endpoints

- `GET /` - Root endpoint
- `GET /health` - Health check
- `POST /graph/create` - Create workflow (to be implemented)
- `POST /graph/run` - Execute workflow (to be implemented)
- `GET /graph/state/{run_id}` - Get execution state (to be implemented)

## Development

The project uses:
- **FastAPI** for the REST API
- **Pydantic** for data validation and serialization
- **Hypothesis** for property-based testing
- **pytest** for unit testing