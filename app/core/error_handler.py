"""
Comprehensive error handling and structured error response system.
"""
import traceback
from typing import Any, Dict, Optional, Union
from datetime import datetime
from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from app.core.exceptions import (
    WorkflowEngineError, WorkflowNotFoundError, RunNotFoundError,
    InvalidWorkflowError, NodeExecutionError, ToolNotFoundError,
    StateValidationError, InfiniteLoopError, ToolRegistryError,
    StateNotFoundError, InvalidStateError
)


class ErrorDetail(BaseModel):
    """Structured error detail information."""
    error_code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error context")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="Error timestamp")
    request_id: Optional[str] = Field(None, description="Request identifier for tracking")


class ErrorResponse(BaseModel):
    """Standardized error response format."""
    error: ErrorDetail = Field(..., description="Error information")
    success: bool = Field(False, description="Always false for error responses")


class ErrorHandler:
    """
    Centralized error handling system for consistent error responses.
    
    Provides structured error responses with proper HTTP status codes,
    error categorization, and detailed context information.
    """
    
    # Error code mappings for different exception types
    ERROR_MAPPINGS = {
        # Workflow Engine Errors
        WorkflowEngineError: ("workflow_engine_error", status.HTTP_400_BAD_REQUEST),
        WorkflowNotFoundError: ("workflow_not_found", status.HTTP_404_NOT_FOUND),
        RunNotFoundError: ("run_not_found", status.HTTP_404_NOT_FOUND),
        InvalidWorkflowError: ("invalid_workflow", status.HTTP_400_BAD_REQUEST),
        NodeExecutionError: ("node_execution_error", status.HTTP_500_INTERNAL_SERVER_ERROR),
        ToolNotFoundError: ("tool_not_found", status.HTTP_400_BAD_REQUEST),
        StateValidationError: ("state_validation_error", status.HTTP_400_BAD_REQUEST),
        InfiniteLoopError: ("infinite_loop_detected", status.HTTP_400_BAD_REQUEST),
        ToolRegistryError: ("tool_registry_error", status.HTTP_500_INTERNAL_SERVER_ERROR),
        StateNotFoundError: ("state_not_found", status.HTTP_404_NOT_FOUND),
        InvalidStateError: ("invalid_state", status.HTTP_400_BAD_REQUEST),
        
        # Standard Python Errors
        ValueError: ("invalid_input", status.HTTP_400_BAD_REQUEST),
        TypeError: ("type_error", status.HTTP_400_BAD_REQUEST),
        KeyError: ("missing_key", status.HTTP_400_BAD_REQUEST),
        AttributeError: ("attribute_error", status.HTTP_500_INTERNAL_SERVER_ERROR),
        
        # Generic fallback
        Exception: ("internal_server_error", status.HTTP_500_INTERNAL_SERVER_ERROR),
    }
    
    @classmethod
    def get_error_info(cls, exception: Exception) -> tuple[str, int]:
        """
        Gets error code and HTTP status for an exception.
        
        Args:
            exception: Exception instance
            
        Returns:
            Tuple of (error_code, http_status_code)
        """
        exception_type = type(exception)
        
        # Check for exact type match first
        if exception_type in cls.ERROR_MAPPINGS:
            return cls.ERROR_MAPPINGS[exception_type]
        
        # Check for inheritance-based match
        for error_type, (code, status_code) in cls.ERROR_MAPPINGS.items():
            if isinstance(exception, error_type):
                return code, status_code
        
        # Fallback to generic error
        return cls.ERROR_MAPPINGS[Exception]
    
    @classmethod
    def create_error_detail(cls, exception: Exception, 
                          request_id: Optional[str] = None,
                          additional_context: Optional[Dict[str, Any]] = None) -> ErrorDetail:
        """
        Creates structured error detail from an exception.
        
        Args:
            exception: Exception instance
            request_id: Optional request identifier
            additional_context: Optional additional context information
            
        Returns:
            ErrorDetail instance with structured error information
        """
        error_code, _ = cls.get_error_info(exception)
        
        # Build error details
        details = {
            "exception_type": type(exception).__name__,
        }
        
        # Add additional context if provided
        if additional_context:
            details.update(additional_context)
        
        # Add traceback for server errors (but not for client errors)
        if error_code in ["internal_server_error", "node_execution_error", "tool_registry_error"]:
            details["traceback"] = traceback.format_exc()
        
        return ErrorDetail(
            error_code=error_code,
            message=str(exception),
            details=details,
            request_id=request_id
        )
    
    @classmethod
    def create_http_exception(cls, exception: Exception,
                            request_id: Optional[str] = None,
                            additional_context: Optional[Dict[str, Any]] = None) -> HTTPException:
        """
        Creates HTTPException with structured error response.
        
        Args:
            exception: Exception instance
            request_id: Optional request identifier
            additional_context: Optional additional context information
            
        Returns:
            HTTPException with structured error detail
        """
        error_code, status_code = cls.get_error_info(exception)
        error_detail = cls.create_error_detail(exception, request_id, additional_context)
        
        return HTTPException(
            status_code=status_code,
            detail=error_detail.model_dump()
        )
    
    @classmethod
    def create_json_response(cls, exception: Exception,
                           request_id: Optional[str] = None,
                           additional_context: Optional[Dict[str, Any]] = None) -> JSONResponse:
        """
        Creates JSONResponse with structured error format.
        
        Args:
            exception: Exception instance
            request_id: Optional request identifier
            additional_context: Optional additional context information
            
        Returns:
            JSONResponse with structured error response
        """
        error_code, status_code = cls.get_error_info(exception)
        error_detail = cls.create_error_detail(exception, request_id, additional_context)
        
        error_response = ErrorResponse(error=error_detail)
        
        return JSONResponse(
            status_code=status_code,
            content=error_response.model_dump()
        )
    
    @classmethod
    def handle_validation_error(cls, field_name: str, field_value: Any, 
                              validation_message: str,
                              request_id: Optional[str] = None) -> HTTPException:
        """
        Creates HTTPException for validation errors.
        
        Args:
            field_name: Name of the field that failed validation
            field_value: Value that failed validation
            validation_message: Validation error message
            request_id: Optional request identifier
            
        Returns:
            HTTPException with validation error details
        """
        additional_context = {
            "field_name": field_name,
            "field_value": str(field_value),
            "validation_type": "field_validation"
        }
        
        validation_error = ValueError(validation_message)
        return cls.create_http_exception(validation_error, request_id, additional_context)
    
    @classmethod
    def handle_workflow_error(cls, workflow_id: str, operation: str, 
                            exception: Exception,
                            request_id: Optional[str] = None) -> HTTPException:
        """
        Creates HTTPException for workflow-specific errors.
        
        Args:
            workflow_id: Workflow identifier
            operation: Operation that failed
            exception: Original exception
            request_id: Optional request identifier
            
        Returns:
            HTTPException with workflow error context
        """
        additional_context = {
            "workflow_id": workflow_id,
            "operation": operation,
            "error_category": "workflow_operation"
        }
        
        return cls.create_http_exception(exception, request_id, additional_context)
    
    @classmethod
    def handle_execution_error(cls, run_id: str, node_id: Optional[str],
                             exception: Exception,
                             request_id: Optional[str] = None) -> HTTPException:
        """
        Creates HTTPException for execution errors.
        
        Args:
            run_id: Execution run identifier
            node_id: Node identifier where error occurred
            exception: Original exception
            request_id: Optional request identifier
            
        Returns:
            HTTPException with execution error context
        """
        additional_context = {
            "run_id": run_id,
            "error_category": "execution_error"
        }
        
        if node_id:
            additional_context["node_id"] = node_id
        
        return cls.create_http_exception(exception, request_id, additional_context)
    
    @classmethod
    def handle_state_error(cls, run_id: str, operation: str,
                         exception: Exception,
                         request_id: Optional[str] = None) -> HTTPException:
        """
        Creates HTTPException for state management errors.
        
        Args:
            run_id: Run identifier
            operation: State operation that failed
            exception: Original exception
            request_id: Optional request identifier
            
        Returns:
            HTTPException with state error context
        """
        additional_context = {
            "run_id": run_id,
            "operation": operation,
            "error_category": "state_management"
        }
        
        return cls.create_http_exception(exception, request_id, additional_context)


def create_error_handler_middleware():
    """
    Creates FastAPI middleware for global error handling.
    
    Returns:
        Middleware function for handling uncaught exceptions
    """
    async def error_handler_middleware(request: Request, call_next):
        """
        Global error handling middleware.
        
        Catches uncaught exceptions and returns structured error responses.
        """
        try:
            response = await call_next(request)
            return response
        except Exception as exc:
            # Generate request ID for tracking
            request_id = getattr(request.state, 'request_id', None)
            
            # Create structured error response
            return ErrorHandler.create_json_response(
                exception=exc,
                request_id=request_id,
                additional_context={
                    "path": str(request.url.path),
                    "method": request.method,
                    "middleware_caught": True
                }
            )
    
    return error_handler_middleware