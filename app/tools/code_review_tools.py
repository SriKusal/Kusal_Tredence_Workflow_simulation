"""
Built-in tools for code review workflow.
"""
import ast
import re
from typing import Any, Dict, List


def extract_functions(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract function definitions from code.
    
    Args:
        state: Workflow state containing 'code' key with source code
        
    Returns:
        Updated state with 'functions' key containing extracted function info
    """
    code = state.get('code', '')
    if not isinstance(code, str):
        return {**state, 'functions': [], 'error': 'Code must be a string'}
    
    functions = []
    
    try:
        # Parse the code into an AST
        tree = ast.parse(code)
        
        # Extract function definitions
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                func_info = {
                    'name': node.name,
                    'line_start': node.lineno,
                    'line_end': node.end_lineno or node.lineno,
                    'args': [arg.arg for arg in node.args.args],
                    'docstring': ast.get_docstring(node),
                    'is_async': False
                }
                functions.append(func_info)
            elif isinstance(node, ast.AsyncFunctionDef):
                func_info = {
                    'name': node.name,
                    'line_start': node.lineno,
                    'line_end': node.end_lineno or node.lineno,
                    'args': [arg.arg for arg in node.args.args],
                    'docstring': ast.get_docstring(node),
                    'is_async': True
                }
                functions.append(func_info)
    
    except SyntaxError as e:
        return {**state, 'functions': [], 'error': f'Syntax error in code: {e}'}
    except Exception as e:
        return {**state, 'functions': [], 'error': f'Error parsing code: {e}'}
    
    return {**state, 'functions': functions}


def check_complexity(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Check code complexity metrics.
    
    Args:
        state: Workflow state containing 'code' and 'functions' keys
        
    Returns:
        Updated state with 'complexity_score' and 'complexity_issues' keys
    """
    code = state.get('code', '')
    functions = state.get('functions', [])
    
    if not isinstance(code, str):
        return {**state, 'complexity_score': 0, 'complexity_issues': ['Code must be a string']}
    
    complexity_issues = []
    complexity_score = 0
    
    try:
        # Simple complexity metrics
        lines = code.split('\n')
        non_empty_lines = [line for line in lines if line.strip()]
        
        # Line count penalty
        line_count = len(non_empty_lines)
        if line_count > 100:
            complexity_issues.append(f'High line count: {line_count} lines')
            complexity_score += 2
        elif line_count > 50:
            complexity_issues.append(f'Moderate line count: {line_count} lines')
            complexity_score += 1
        
        # Function count and length
        for func in functions:
            func_length = func.get('line_end', 0) - func.get('line_start', 0) + 1
            if func_length > 50:
                complexity_issues.append(f"Function '{func['name']}' is too long: {func_length} lines")
                complexity_score += 2
            elif func_length > 20:
                complexity_issues.append(f"Function '{func['name']}' is moderately long: {func_length} lines")
                complexity_score += 1
        
        # Nested complexity (count nested if/for/while statements)
        nested_count = len(re.findall(r'^\s{8,}(if|for|while|try)', code, re.MULTILINE))
        if nested_count > 10:
            complexity_issues.append(f'High nesting complexity: {nested_count} deeply nested statements')
            complexity_score += 2
        elif nested_count > 5:
            complexity_issues.append(f'Moderate nesting complexity: {nested_count} deeply nested statements')
            complexity_score += 1
        
        # Calculate final score (0-10 scale)
        complexity_score = min(complexity_score, 10)
        
    except Exception as e:
        complexity_issues.append(f'Error analyzing complexity: {e}')
        complexity_score = 5  # Default moderate complexity on error
    
    return {
        **state, 
        'complexity_score': complexity_score,
        'complexity_issues': complexity_issues
    }


def detect_issues(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Detect potential issues in code.
    
    Args:
        state: Workflow state containing 'code' and 'functions' keys
        
    Returns:
        Updated state with 'issues' key containing detected problems
    """
    code = state.get('code', '')
    functions = state.get('functions', [])
    
    if not isinstance(code, str):
        return {**state, 'issues': ['Code must be a string']}
    
    issues = []
    
    try:
        # Check for common issues
        
        # Missing docstrings
        for func in functions:
            if not func.get('docstring'):
                issues.append(f"Function '{func['name']}' missing docstring")
        
        # Long lines
        lines = code.split('\n')
        for i, line in enumerate(lines, 1):
            if len(line) > 100:
                issues.append(f'Line {i} exceeds 100 characters ({len(line)} chars)')
        
        # TODO comments
        todo_matches = re.findall(r'#.*TODO.*', code, re.IGNORECASE)
        if todo_matches:
            issues.append(f'Found {len(todo_matches)} TODO comments')
        
        # Potential security issues
        security_patterns = [
            (r'eval\s*\(', 'Use of eval() function'),
            (r'exec\s*\(', 'Use of exec() function'),
            (r'__import__\s*\(', 'Use of __import__() function'),
            (r'input\s*\(', 'Use of input() function (potential security risk)'),
        ]
        
        for pattern, message in security_patterns:
            if re.search(pattern, code):
                issues.append(message)
        
        # Code style issues
        if re.search(r'^\s*print\s*\(', code, re.MULTILINE):
            issues.append('Found print statements (consider using logging)')
        
        # Unused imports (simple check)
        import_matches = re.findall(r'^import\s+(\w+)', code, re.MULTILINE)
        import_matches.extend(re.findall(r'^from\s+\w+\s+import\s+(\w+)', code, re.MULTILINE))
        
        for imported in import_matches:
            if imported not in code.replace(f'import {imported}', '').replace(f'from ', ''):
                # Simple check - might have false positives
                pass  # Skip unused import detection for now as it's complex
        
    except Exception as e:
        issues.append(f'Error detecting issues: {e}')
    
    return {**state, 'issues': issues}


def suggest_improvements(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Suggest improvements for code quality.
    
    Args:
        state: Workflow state containing analysis results
        
    Returns:
        Updated state with 'suggestions' and 'quality_score' keys
    """
    complexity_score = state.get('complexity_score', 0)
    complexity_issues = state.get('complexity_issues', [])
    issues = state.get('issues', [])
    functions = state.get('functions', [])
    
    suggestions = []
    
    # Complexity-based suggestions
    if complexity_score > 7:
        suggestions.append('Consider breaking down complex functions into smaller, more focused functions')
        suggestions.append('Review nested logic and consider extracting helper functions')
    elif complexity_score > 4:
        suggestions.append('Consider refactoring longer functions for better maintainability')
    
    # Issue-based suggestions
    if any('missing docstring' in issue for issue in issues):
        suggestions.append('Add docstrings to all functions for better documentation')
    
    if any('exceeds 100 characters' in issue for issue in issues):
        suggestions.append('Break long lines for better readability (PEP 8 recommends 79-88 characters)')
    
    if any('TODO' in issue for issue in issues):
        suggestions.append('Address TODO comments before finalizing code')
    
    if any('security risk' in issue for issue in issues):
        suggestions.append('Review and address potential security vulnerabilities')
    
    if any('print statements' in issue for issue in issues):
        suggestions.append('Replace print statements with proper logging')
    
    # Function-specific suggestions
    if len(functions) == 0:
        suggestions.append('Consider organizing code into functions for better structure')
    elif len(functions) > 20:
        suggestions.append('Consider organizing functions into classes or modules')
    
    # Calculate quality score (0-10, higher is better)
    base_score = 10
    base_score -= min(complexity_score, 5)  # Complexity penalty
    base_score -= min(len(issues), 5)  # Issues penalty
    quality_score = max(base_score, 0)
    
    return {
        **state,
        'suggestions': suggestions,
        'quality_score': quality_score
    }