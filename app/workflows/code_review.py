"""
Code review workflow definition.

This module defines a complete code review workflow that processes code through
multiple analysis steps with quality-based looping until standards are met.
"""
from typing import Dict, Any, List
from app.models.workflow import WorkflowDefinition, NodeDefinition, EdgeDefinition


def create_code_review_workflow() -> Dict[str, Any]:
    """
    Create the code review workflow definition.
    
    The workflow follows this process:
    1. Extract functions from code
    2. Check complexity metrics
    3. Detect potential issues
    4. Suggest improvements and calculate quality score
    5. Loop back to improvements if quality score < 7
    6. Complete when quality score >= 7
    
    Returns:
        Dictionary containing nodes and edges for workflow creation
    """
    
    # Define workflow nodes
    nodes = {
        "extract_functions": {
            "function_name": "extract_functions",
            "parameters": {},
            "next_nodes": ["check_complexity"]
        },
        
        "check_complexity": {
            "function_name": "check_complexity", 
            "parameters": {},
            "next_nodes": ["detect_issues"]
        },
        
        "detect_issues": {
            "function_name": "detect_issues",
            "parameters": {},
            "next_nodes": ["suggest_improvements"]
        },
        
        "suggest_improvements": {
            "function_name": "suggest_improvements",
            "parameters": {},
            "next_nodes": [],  # Will be handled by edges for conditional routing
            "loop_condition": "state.get('quality_score', 0) < 7"  # Loop if quality score is below threshold
        }
    }
    
    # Define workflow edges for sequential routing
    edges = [
        {
            "from_node": "extract_functions",
            "to_node": "check_complexity"
        },
        {
            "from_node": "check_complexity", 
            "to_node": "detect_issues"
        },
        {
            "from_node": "detect_issues",
            "to_node": "suggest_improvements"
        }
        # No edge from suggest_improvements - it uses loop_condition to repeat itself
        # Workflow ends when loop condition becomes false
    ]
    
    return {
        "nodes": nodes,
        "edges": edges
    }


def get_code_review_workflow_info() -> Dict[str, Any]:
    """
    Get information about the code review workflow.
    
    Returns:
        Dictionary with workflow metadata and description
    """
    return {
        "name": "Code Review Workflow",
        "description": "Automated code review process with quality-based iteration",
        "entry_point": "extract_functions",
        "quality_threshold": 7,
        "steps": [
            "Extract function definitions and metadata",
            "Analyze code complexity metrics", 
            "Detect potential issues and problems",
            "Generate improvement suggestions and quality score",
            "Loop until quality score meets threshold (>= 7)"
        ],
        "required_input": {
            "code": "Source code string to analyze"
        },
        "output_keys": [
            "functions", "complexity_score", "complexity_issues",
            "issues", "suggestions", "quality_score"
        ]
    }