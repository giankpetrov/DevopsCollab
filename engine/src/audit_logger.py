"""
Audit logging module for Antigravity Agent.

Provides secure audit trail for:
- Tool execution
- API calls
- Configuration changes
- Errors and exceptions
"""

import logging
import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from pathlib import Path

from src.config import settings


class AuditLogger:
    """Secure audit logger with JSON formatting."""

    def __init__(self):
        """Initialize audit logger."""
        self.logger = logging.getLogger("audit")
        self._setup_logger()

    def _setup_logger(self) -> None:
        """Setup audit logger with file handler."""
        # Create logs directory if needed
        logs_dir = settings.artifacts_path / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)

        # Create file handler
        log_file = logs_dir / f"audit-{datetime.now(timezone.utc).strftime('%Y%m%d')}.jsonl"
        handler = logging.FileHandler(log_file)

        # Use JSON formatter
        formatter = logging.Formatter("%(message)s")
        handler.setFormatter(formatter)

        # Set level and add handler
        self.logger.setLevel(logging.INFO)
        self.logger.addHandler(handler)

    def log_tool_execution(
        self,
        tool_name: str,
        success: bool,
        duration_ms: float,
        args_summary: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Log tool execution.

        Args:
            tool_name: Name of the tool executed
            success: Whether execution succeeded
            duration_ms: Execution duration in milliseconds
            args_summary: Summary of arguments (without sensitive data)
        """
        self.logger.info(
            json.dumps({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event_type": "tool_execution",
                "tool_name": tool_name,
                "success": success,
                "duration_ms": duration_ms,
                "args_summary": args_summary or {},
            })
        )

    def log_api_call(
        self,
        api_name: str,
        endpoint: str,
        status_code: Optional[int],
        duration_ms: float,
    ) -> None:
        """
        Log API call.

        Args:
            api_name: Name of API (e.g., "openai", "gemini")
            endpoint: API endpoint (without sensitive data)
            status_code: HTTP status code
            duration_ms: Request duration in milliseconds
        """
        self.logger.info(
            json.dumps({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event_type": "api_call",
                "api_name": api_name,
                "endpoint": endpoint,
                "status_code": status_code,
                "duration_ms": duration_ms,
            })
        )

    def log_error(
        self,
        error_type: str,
        error_message: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Log error or exception.

        Args:
            error_type: Type of error (e.g., "InvalidInput", "APIError")
            error_message: Error message (without sensitive data)
            context: Additional context for debugging
        """
        self.logger.error(
            json.dumps({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event_type": "error",
                "error_type": error_type,
                "error_message": error_message,
                "context": context or {},
            })
        )

    def log_security_event(
        self,
        event_type: str,
        description: str,
        severity: str = "info",
    ) -> None:
        """
        Log security-related event.

        Args:
            event_type: Type of security event
            description: Event description
            severity: Severity level (info, warning, error)
        """
        level = getattr(logging, severity.upper(), logging.INFO)
        self.logger.log(
            level,
            json.dumps({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event_type": f"security_{event_type}",
                "description": description,
                "severity": severity,
            })
        )

    def log_code_execution(
        self,
        code_length: int,
        timeout_sec: int,
        success: bool,
        exit_code: Optional[int],
    ) -> None:
        """
        Log code execution attempt.

        Args:
            code_length: Length of code executed
            timeout_sec: Timeout in seconds
            success: Whether execution succeeded
            exit_code: Process exit code
        """
        self.logger.info(
            json.dumps({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "event_type": "code_execution",
                "code_length": code_length,
                "timeout_sec": timeout_sec,
                "success": success,
                "exit_code": exit_code,
            })
        )


# Global audit logger instance
_audit_logger = None


def get_audit_logger() -> AuditLogger:
    """Get or create global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger
