#!/usr/bin/env python3
"""
Script to verify the project setup is complete and working.
"""
import sys
import os
from pathlib import Path

def check_file_exists(filepath):
    """Check if a file exists and print status."""
    if Path(filepath).exists():
        print(f"✓ {filepath}")
        return True
    else:
        print(f"✗ {filepath}")
        return False

def main():
    """Main verification function."""
    print("Verifying Workflow Engine Project Setup...")
    print("=" * 50)
    
    # Check project structure
    required_files = [
        "app/__init__.py",
        "app/main.py",
        "app/models/__init__.py",
        "app/models/workflow.py",
        "app/core/__init__.py",
        "app/core/interfaces.py",
        "app/core/exceptions.py",
        "app/core/config.py",
        "app/api/__init__.py",
        "tests/__init__.py",
        "tests/test_setup.py",
        "requirements.txt",
        "pyproject.toml",
        "README.md"
    ]
    
    print("\nChecking project structure:")
    all_files_exist = True
    for file in required_files:
        if not check_file_exists(file):
            all_files_exist = False
    
    # Check imports
    print("\nChecking imports:")
    try:
        from app.main import app
        print("✓ FastAPI app import")
    except ImportError as e:
        print(f"✗ FastAPI app import: {e}")
        all_files_exist = False
    
    try:
        from app.models.workflow import WorkflowDefinition, NodeDefinition, EdgeDefinition
        print("✓ Workflow models import")
    except ImportError as e:
        print(f"✗ Workflow models import: {e}")
        all_files_exist = False
    
    try:
        from app.core.interfaces import WorkflowEngineInterface, StateManagerInterface, ToolRegistryInterface
        print("✓ Core interfaces import")
    except ImportError as e:
        print(f"✗ Core interfaces import: {e}")
        all_files_exist = False
    
    try:
        from app.core.exceptions import WorkflowEngineError
        print("✓ Custom exceptions import")
    except ImportError as e:
        print(f"✗ Custom exceptions import: {e}")
        all_files_exist = False
    
    # Summary
    print("\n" + "=" * 50)
    if all_files_exist:
        print("✓ Project setup verification PASSED")
        print("✓ All required files and imports are working correctly")
        print("✓ Ready to proceed with implementation tasks")
        return 0
    else:
        print("✗ Project setup verification FAILED")
        print("✗ Some files or imports are missing")
        return 1

if __name__ == "__main__":
    sys.exit(main())