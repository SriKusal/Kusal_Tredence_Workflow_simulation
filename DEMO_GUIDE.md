# Workflow Engine Demo Guide

## What is the Workflow Engine?

The Workflow Engine is a **graph-based processing system** that allows you to:

- **Create workflows** with connected processing steps (nodes)
- **Execute workflows** with shared state between steps  
- **Handle branching, loops, and conditional logic**
- **Monitor execution progress** via REST APIs
- **Register reusable tools** for common processing functions

Think of it like a visual programming system where you define a flowchart of processing steps, and the engine executes them automatically with proper state management.

## Key Features

### 🔄 **Workflow Execution**
- Sequential node execution with shared state
- Conditional branching based on state values
- Loop support with infinite loop prevention
- Graceful error handling and recovery

### 🛠️ **Tool Registry**
- Register reusable Python functions as tools
- Built-in code review tools (extract functions, check complexity, detect issues, suggest improvements)
- Function signature validation
- Easy tool management

### 📊 **State Management**
- Persistent state across workflow execution
- State validation and consistency checks
- Run tracking with unique identifiers
- Complete execution logging

### 🌐 **REST API**
- Create workflows via JSON definitions
- Execute workflows with initial state
- Monitor execution progress in real-time
- Built-in code review workflow endpoint

## Demo: Code Review Workflow

### 1. Start the Server
```bash
source venv/bin/activate
python -m uvicorn app.main:app --reload --port 8000
```

### 2. Check Health
```bash
curl http://localhost:8000/health
# Response: {"status":"healthy"}
```

### 3. List Available Workflows
```bash
curl http://localhost:8000/graph/workflows
```

### 4. Execute Code Review (Good Code)
```bash
curl -X POST http://localhost:8000/graph/code-review \
  -H "Content-Type: application/json" \
  -d '{
    "code": "def calculate_sum(numbers: list) -> int:\n    \"\"\"Calculate the sum of a list of numbers.\"\"\"\n    if not numbers:\n        return 0\n    return sum(numbers)"
  }'
```

**Result:** Quality score 10/10, workflow completes successfully

### 5. Execute Code Review (Poor Code)
```bash
curl -X POST http://localhost:8000/graph/code-review \
  -H "Content-Type: application/json" \
  -d '{
    "code": "def bad_function(x,y,z,a,b,c,d,e,f,g):\n    if x > 0:\n        if y > 0:\n            result = eval(\"x + y\")\n            return result\n    return 0"
  }'
```

**Result:** Detects multiple issues, loops until quality improves or hits safety limit

### 6. Monitor Execution State
```bash
curl http://localhost:8000/graph/state/{run_id}
```

## Creating Custom Workflows

### Basic Workflow Structure
```json
{
  "nodes": {
    "start": {
      "function_name": "my_tool",
      "parameters": {"param1": "value1"},
      "next_nodes": ["next_step"]
    },
    "next_step": {
      "function_name": "another_tool",
      "parameters": {}
    }
  },
  "edges": [
    {"from_node": "start", "to_node": "next_step"}
  ]
}
```

### With Conditional Branching
```json
{
  "nodes": {
    "decision": {
      "function_name": "process_data",
      "next_nodes": ["path_a", "path_b"]
    },
    "path_a": {"function_name": "handle_success"},
    "path_b": {"function_name": "handle_failure"}
  },
  "edges": [
    {
      "from_node": "decision", 
      "to_node": "path_a", 
      "condition": "state['success'] == True"
    },
    {
      "from_node": "decision", 
      "to_node": "path_b"
    }
  ]
}
```

### With Loops
```json
{
  "nodes": {
    "process": {
      "function_name": "process_item",
      "loop_condition": "state.get('items_remaining', 0) > 0",
      "next_nodes": ["finish"]
    },
    "finish": {"function_name": "cleanup"}
  }
}
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/graph/create` | POST | Create new workflow |
| `/graph/run` | POST | Execute workflow |
| `/graph/state/{run_id}` | GET | Get execution state |
| `/graph/code-review` | POST | Run code review workflow |
| `/graph/workflows` | GET | List registered workflows |

## Built-in Code Review Tools

1. **extract_functions** - Parses Python code and extracts function definitions
2. **check_complexity** - Analyzes code complexity and identifies complex functions  
3. **detect_issues** - Finds code quality issues (long lines, TODOs, eval usage, missing docstrings)
4. **suggest_improvements** - Generates improvement suggestions and calculates quality score

## Use Cases

### 🔍 **Code Analysis Pipelines**
- Automated code review workflows
- Quality gate enforcement
- Technical debt analysis

### 📊 **Data Processing Workflows**  
- ETL pipelines with conditional logic
- Data validation and transformation
- Multi-step data analysis

### 🧪 **Testing Workflows**
- Test execution with branching based on results
- Automated testing pipelines
- Quality assurance processes

### 🚀 **Deployment Workflows**
- Multi-environment deployment with conditions
- Rollback logic based on health checks
- Infrastructure provisioning workflows

## Architecture Benefits

- **Modular Design**: Reusable tools and clear separation of concerns
- **State Management**: Reliable state persistence and consistency
- **Error Handling**: Comprehensive error handling with graceful degradation
- **Monitoring**: Complete execution logging and real-time monitoring
- **Scalability**: Designed for extension with new tools and workflows
- **Safety**: Infinite loop prevention and resource management

## Getting Started

1. **Clone and Setup**
   ```bash
   git clone <repository>
   cd workflow-engine
   pip install -r requirements.txt
   ```

2. **Run Tests**
   ```bash
   python -m pytest tests/ -v
   ```

3. **Start Server**
   ```bash
   python -m uvicorn app.main:app --reload --port 8000
   ```

4. **Try the Demo**
   - Use the code review examples above
   - Create your own workflows
   - Monitor execution progress

The workflow engine provides a solid foundation for building complex, automated processing pipelines with proper state management, error handling, and monitoring capabilities.