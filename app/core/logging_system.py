"""
Comprehensive execution logging system for workflow operations.
"""
import json
import logging
from typing import Any, Dict, List, Optional, Union
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field
from app.models.workflow import LogEntry


class LogLevel(str, Enum):
    """Enhanced log levels for workflow execution."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class LogCategory(str, Enum):
    """Categories for different types of log entries."""
    SYSTEM = "system"
    WORKFLOW = "workflow"
    NODE_EXECUTION = "node_execution"
    STATE_MANAGEMENT = "state_management"
    TOOL_REGISTRY = "tool_registry"
    API_REQUEST = "api_request"
    ERROR_HANDLING = "error_handling"
    PERFORMANCE = "performance"


class DetailedLogEntry(BaseModel):
    """Enhanced log entry with additional metadata."""
    timestamp: datetime = Field(default_factory=datetime.now, description="Log entry timestamp")
    run_id: Optional[str] = Field(None, description="Associated run identifier")
    node_id: Optional[str] = Field(None, description="Node that generated this log entry")
    category: LogCategory = Field(LogCategory.SYSTEM, description="Log category")
    level: LogLevel = Field(LogLevel.INFO, description="Log level")
    message: str = Field(..., min_length=1, description="Log message")
    operation: Optional[str] = Field(None, description="Operation being performed")
    duration_ms: Optional[float] = Field(None, description="Operation duration in milliseconds")
    data: Optional[Dict[str, Any]] = Field(None, description="Additional structured data")
    error_details: Optional[Dict[str, Any]] = Field(None, description="Error-specific details")
    
    def to_log_entry(self) -> LogEntry:
        """Convert to standard LogEntry format."""
        # Combine all additional data into the data field
        combined_data = {}
        if self.data:
            combined_data.update(self.data)
        
        # Add metadata
        combined_data.update({
            "category": self.category.value,
            "operation": self.operation,
            "duration_ms": self.duration_ms
        })
        
        if self.error_details:
            combined_data["error_details"] = self.error_details
        
        return LogEntry(
            timestamp=self.timestamp,
            node_id=self.node_id or "system",
            message=self.message,
            level=self.level.value,
            data=combined_data if combined_data else None
        )


class ExecutionLogger:
    """
    Comprehensive logging system for workflow execution.
    
    Provides structured logging with categorization, performance tracking,
    and detailed context information for debugging and monitoring.
    """
    
    def __init__(self, enable_performance_logging: bool = True):
        """
        Initialize the execution logger.
        
        Args:
            enable_performance_logging: Whether to track operation durations
        """
        self.enable_performance_logging = enable_performance_logging
        self._operation_start_times: Dict[str, datetime] = {}
        
        # Configure Python logging
        self._setup_python_logging()
    
    def _setup_python_logging(self):
        """Set up Python logging configuration."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.python_logger = logging.getLogger('workflow_engine')
    
    def start_operation(self, operation_id: str) -> None:
        """
        Start tracking an operation for performance logging.
        
        Args:
            operation_id: Unique identifier for the operation
        """
        if self.enable_performance_logging:
            self._operation_start_times[operation_id] = datetime.now()
    
    def end_operation(self, operation_id: str) -> Optional[float]:
        """
        End tracking an operation and return duration.
        
        Args:
            operation_id: Unique identifier for the operation
            
        Returns:
            Duration in milliseconds, or None if operation wasn't tracked
        """
        if not self.enable_performance_logging or operation_id not in self._operation_start_times:
            return None
        
        start_time = self._operation_start_times.pop(operation_id)
        duration = (datetime.now() - start_time).total_seconds() * 1000
        return duration
    
    def log_system_event(self, message: str, level: LogLevel = LogLevel.INFO,
                        operation: Optional[str] = None,
                        data: Optional[Dict[str, Any]] = None) -> DetailedLogEntry:
        """
        Log a system-level event.
        
        Args:
            message: Log message
            level: Log level
            operation: Operation being performed
            data: Additional structured data
            
        Returns:
            DetailedLogEntry instance
        """
        log_entry = DetailedLogEntry(
            category=LogCategory.SYSTEM,
            level=level,
            message=message,
            operation=operation,
            data=data
        )
        
        # Also log to Python logger
        self.python_logger.log(
            getattr(logging, level.value.upper()),
            f"[SYSTEM] {message}"
        )
        
        return log_entry
    
    def log_workflow_event(self, run_id: str, message: str,
                          level: LogLevel = LogLevel.INFO,
                          operation: Optional[str] = None,
                          data: Optional[Dict[str, Any]] = None) -> DetailedLogEntry:
        """
        Log a workflow-level event.
        
        Args:
            run_id: Run identifier
            message: Log message
            level: Log level
            operation: Operation being performed
            data: Additional structured data
            
        Returns:
            DetailedLogEntry instance
        """
        log_entry = DetailedLogEntry(
            run_id=run_id,
            category=LogCategory.WORKFLOW,
            level=level,
            message=message,
            operation=operation,
            data=data
        )
        
        # Also log to Python logger
        self.python_logger.log(
            getattr(logging, level.value.upper()),
            f"[WORKFLOW:{run_id}] {message}"
        )
        
        return log_entry
    
    def log_node_execution(self, run_id: str, node_id: str, message: str,
                          level: LogLevel = LogLevel.INFO,
                          operation: Optional[str] = None,
                          duration_ms: Optional[float] = None,
                          data: Optional[Dict[str, Any]] = None) -> DetailedLogEntry:
        """
        Log a node execution event.
        
        Args:
            run_id: Run identifier
            node_id: Node identifier
            message: Log message
            level: Log level
            operation: Operation being performed
            duration_ms: Operation duration in milliseconds
            data: Additional structured data
            
        Returns:
            DetailedLogEntry instance
        """
        log_entry = DetailedLogEntry(
            run_id=run_id,
            node_id=node_id,
            category=LogCategory.NODE_EXECUTION,
            level=level,
            message=message,
            operation=operation,
            duration_ms=duration_ms,
            data=data
        )
        
        # Also log to Python logger
        duration_info = f" ({duration_ms:.2f}ms)" if duration_ms else ""
        self.python_logger.log(
            getattr(logging, level.value.upper()),
            f"[NODE:{run_id}:{node_id}] {message}{duration_info}"
        )
        
        return log_entry
    
    def log_state_operation(self, run_id: str, operation: str, message: str,
                           level: LogLevel = LogLevel.INFO,
                           data: Optional[Dict[str, Any]] = None) -> DetailedLogEntry:
        """
        Log a state management operation.
        
        Args:
            run_id: Run identifier
            operation: State operation being performed
            message: Log message
            level: Log level
            data: Additional structured data
            
        Returns:
            DetailedLogEntry instance
        """
        log_entry = DetailedLogEntry(
            run_id=run_id,
            category=LogCategory.STATE_MANAGEMENT,
            level=level,
            message=message,
            operation=operation,
            data=data
        )
        
        # Also log to Python logger
        self.python_logger.log(
            getattr(logging, level.value.upper()),
            f"[STATE:{run_id}] {operation}: {message}"
        )
        
        return log_entry
    
    def log_tool_operation(self, tool_name: str, operation: str, message: str,
                          level: LogLevel = LogLevel.INFO,
                          run_id: Optional[str] = None,
                          data: Optional[Dict[str, Any]] = None) -> DetailedLogEntry:
        """
        Log a tool registry operation.
        
        Args:
            tool_name: Tool name
            operation: Tool operation being performed
            message: Log message
            level: Log level
            run_id: Optional run identifier
            data: Additional structured data
            
        Returns:
            DetailedLogEntry instance
        """
        log_entry = DetailedLogEntry(
            run_id=run_id,
            category=LogCategory.TOOL_REGISTRY,
            level=level,
            message=message,
            operation=operation,
            data={**(data or {}), "tool_name": tool_name}
        )
        
        # Also log to Python logger
        run_info = f":{run_id}" if run_id else ""
        self.python_logger.log(
            getattr(logging, level.value.upper()),
            f"[TOOL{run_info}] {tool_name}: {message}"
        )
        
        return log_entry
    
    def log_api_request(self, method: str, path: str, message: str,
                       level: LogLevel = LogLevel.INFO,
                       request_id: Optional[str] = None,
                       duration_ms: Optional[float] = None,
                       data: Optional[Dict[str, Any]] = None) -> DetailedLogEntry:
        """
        Log an API request event.
        
        Args:
            method: HTTP method
            path: Request path
            message: Log message
            level: Log level
            request_id: Optional request identifier
            duration_ms: Request duration in milliseconds
            data: Additional structured data
            
        Returns:
            DetailedLogEntry instance
        """
        log_entry = DetailedLogEntry(
            category=LogCategory.API_REQUEST,
            level=level,
            message=message,
            operation=f"{method} {path}",
            duration_ms=duration_ms,
            data={**(data or {}), "method": method, "path": path, "request_id": request_id}
        )
        
        # Also log to Python logger
        duration_info = f" ({duration_ms:.2f}ms)" if duration_ms else ""
        request_info = f"[{request_id}]" if request_id else ""
        self.python_logger.log(
            getattr(logging, level.value.upper()),
            f"[API{request_info}] {method} {path}: {message}{duration_info}"
        )
        
        return log_entry
    
    def log_error(self, message: str, exception: Exception,
                 category: LogCategory = LogCategory.ERROR_HANDLING,
                 run_id: Optional[str] = None,
                 node_id: Optional[str] = None,
                 operation: Optional[str] = None,
                 data: Optional[Dict[str, Any]] = None) -> DetailedLogEntry:
        """
        Log an error with detailed exception information.
        
        Args:
            message: Error message
            exception: Exception instance
            category: Log category
            run_id: Optional run identifier
            node_id: Optional node identifier
            operation: Operation that failed
            data: Additional structured data
            
        Returns:
            DetailedLogEntry instance
        """
        error_details = {
            "exception_type": type(exception).__name__,
            "exception_message": str(exception),
        }
        
        # Add traceback for debugging
        import traceback
        error_details["traceback"] = traceback.format_exc()
        
        log_entry = DetailedLogEntry(
            run_id=run_id,
            node_id=node_id,
            category=category,
            level=LogLevel.ERROR,
            message=message,
            operation=operation,
            data=data,
            error_details=error_details
        )
        
        # Also log to Python logger
        context_info = []
        if run_id:
            context_info.append(f"run:{run_id}")
        if node_id:
            context_info.append(f"node:{node_id}")
        context_str = f"[{':'.join(context_info)}]" if context_info else ""
        
        self.python_logger.error(
            f"[ERROR{context_str}] {message}: {exception}"
        )
        
        return log_entry
    
    def log_performance_metric(self, metric_name: str, value: float,
                             unit: str = "ms",
                             run_id: Optional[str] = None,
                             operation: Optional[str] = None,
                             data: Optional[Dict[str, Any]] = None) -> DetailedLogEntry:
        """
        Log a performance metric.
        
        Args:
            metric_name: Name of the metric
            value: Metric value
            unit: Unit of measurement
            run_id: Optional run identifier
            operation: Operation being measured
            data: Additional structured data
            
        Returns:
            DetailedLogEntry instance
        """
        log_entry = DetailedLogEntry(
            run_id=run_id,
            category=LogCategory.PERFORMANCE,
            level=LogLevel.INFO,
            message=f"Performance metric: {metric_name} = {value} {unit}",
            operation=operation,
            data={
                **(data or {}),
                "metric_name": metric_name,
                "metric_value": value,
                "metric_unit": unit
            }
        )
        
        # Also log to Python logger
        run_info = f"[{run_id}]" if run_id else ""
        self.python_logger.info(
            f"[PERF{run_info}] {metric_name}: {value} {unit}"
        )
        
        return log_entry
    
    def create_execution_summary(self, run_id: str, execution_log: List[LogEntry]) -> Dict[str, Any]:
        """
        Create a summary of execution log entries.
        
        Args:
            run_id: Run identifier
            execution_log: List of log entries
            
        Returns:
            Dictionary with execution summary statistics
        """
        summary = {
            "run_id": run_id,
            "total_entries": len(execution_log),
            "log_levels": {},
            "categories": {},
            "nodes_executed": set(),
            "operations": set(),
            "errors": [],
            "performance_metrics": {},
            "execution_timeline": []
        }
        
        for entry in execution_log:
            # Count log levels
            level = entry.level
            summary["log_levels"][level] = summary["log_levels"].get(level, 0) + 1
            
            # Extract category from data if available
            category = entry.data.get("category", "unknown") if entry.data else "unknown"
            summary["categories"][category] = summary["categories"].get(category, 0) + 1
            
            # Track nodes
            if entry.node_id and entry.node_id != "system":
                summary["nodes_executed"].add(entry.node_id)
            
            # Track operations
            if entry.data and "operation" in entry.data:
                summary["operations"].add(entry.data["operation"])
            
            # Collect errors
            if entry.level == "error":
                summary["errors"].append({
                    "timestamp": entry.timestamp.isoformat(),
                    "node_id": entry.node_id,
                    "message": entry.message,
                    "data": entry.data
                })
            
            # Collect performance metrics
            if entry.data and "duration_ms" in entry.data and entry.data["duration_ms"] is not None:
                operation = entry.data.get("operation", "unknown")
                if operation not in summary["performance_metrics"]:
                    summary["performance_metrics"][operation] = []
                summary["performance_metrics"][operation].append(entry.data["duration_ms"])
            
            # Build timeline
            summary["execution_timeline"].append({
                "timestamp": entry.timestamp.isoformat(),
                "node_id": entry.node_id,
                "level": entry.level,
                "message": entry.message[:100] + "..." if len(entry.message) > 100 else entry.message
            })
        
        # Convert sets to lists for JSON serialization
        summary["nodes_executed"] = list(summary["nodes_executed"])
        summary["operations"] = list(summary["operations"])
        
        # Calculate performance statistics
        for operation, durations in summary["performance_metrics"].items():
            if durations:
                summary["performance_metrics"][operation] = {
                    "count": len(durations),
                    "total_ms": sum(durations),
                    "avg_ms": sum(durations) / len(durations),
                    "min_ms": min(durations),
                    "max_ms": max(durations)
                }
        
        return summary


# Global logger instance
execution_logger = ExecutionLogger()