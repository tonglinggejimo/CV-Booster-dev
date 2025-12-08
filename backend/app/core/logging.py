"""
Logging configuration for the backend application.
Provides structured logging with different levels and formatters.
"""
import logging
import sys
from datetime import datetime
from typing import Optional
from pathlib import Path

from app.core.config import settings


# Custom formatter with colors for console output
class ColoredFormatter(logging.Formatter):
    """Colored log formatter for console output."""

    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
    }
    RESET = '\033[0m'

    def format(self, record):
        # Add color to level name
        if record.levelname in self.COLORS:
            record.levelname = (
                f"{self.COLORS[record.levelname]}{record.levelname}{self.RESET}"
            )
        return super().format(record)


def setup_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    enable_console: bool = True
) -> logging.Logger:
    """
    Setup application logging configuration.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional file path for logging to file
        enable_console: Whether to output to console

    Returns:
        Configured root logger
    """
    # Determine log level
    level = logging.DEBUG if settings.DEBUG else getattr(logging, log_level.upper(), logging.INFO)

    # Create logs directory if logging to file
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Clear existing handlers
    root_logger.handlers.clear()

    # Console handler with colors
    if enable_console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_format = ColoredFormatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        console_handler.setFormatter(console_format)
        root_logger.addHandler(console_handler)

    # File handler (no colors)
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)
        file_format = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        file_handler.setFormatter(file_format)
        root_logger.addHandler(file_handler)

    # Reduce noise from third-party libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    return root_logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a specific module.

    Args:
        name: Logger name (usually __name__)

    Returns:
        Logger instance
    """
    return logging.getLogger(name)


# Request/Response logging helper
class RequestLogger:
    """Helper class for logging HTTP requests and responses."""

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def log_request(
        self,
        method: str,
        path: str,
        user_id: Optional[str] = None,
        body: Optional[dict] = None,
        query_params: Optional[dict] = None
    ):
        """Log incoming request details."""
        log_data = {
            "type": "REQUEST",
            "method": method,
            "path": path,
        }
        if user_id:
            log_data["user_id"] = user_id
        if query_params:
            log_data["query"] = query_params
        if body and settings.DEBUG:
            # Mask sensitive fields
            safe_body = self._mask_sensitive(body)
            log_data["body"] = safe_body

        self.logger.info(f">>> {method} {path} | user={user_id or 'anonymous'}")
        if settings.DEBUG and body:
            self.logger.debug(f"    Request body: {safe_body}")

    def log_response(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        response_data: Optional[dict] = None
    ):
        """Log outgoing response details."""
        level = logging.INFO if status_code < 400 else logging.WARNING

        self.logger.log(
            level,
            f"<<< {method} {path} | status={status_code} | {duration_ms:.2f}ms"
        )

        if settings.DEBUG and response_data and status_code >= 400:
            self.logger.debug(f"    Response: {response_data}")

    def _mask_sensitive(self, data: dict) -> dict:
        """Mask sensitive fields in log output."""
        sensitive_fields = {'password', 'token', 'secret', 'api_key', 'authorization'}
        masked = {}
        for key, value in data.items():
            if key.lower() in sensitive_fields:
                masked[key] = '***MASKED***'
            elif isinstance(value, dict):
                masked[key] = self._mask_sensitive(value)
            else:
                masked[key] = value
        return masked


# LLM logging helper
class LLMLogger:
    """Helper class for logging LLM interactions."""

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def log_request(
        self,
        request_id: str,
        model: str,
        prompt_preview: str,
        user_id: Optional[str] = None
    ):
        """Log LLM request."""
        preview = prompt_preview[:200] + "..." if len(prompt_preview) > 200 else prompt_preview
        self.logger.info(
            f"[LLM] >>> Request {request_id} | model={model} | user={user_id}"
        )
        self.logger.debug(f"[LLM]     Prompt preview: {preview}")

    def log_response(
        self,
        request_id: str,
        success: bool,
        duration_ms: float,
        tokens_used: Optional[int] = None,
        error: Optional[str] = None
    ):
        """Log LLM response."""
        if success:
            self.logger.info(
                f"[LLM] <<< Request {request_id} | success | {duration_ms:.0f}ms"
                + (f" | tokens={tokens_used}" if tokens_used else "")
            )
        else:
            self.logger.error(
                f"[LLM] <<< Request {request_id} | FAILED | {duration_ms:.0f}ms | error={error}"
            )

    def log_mock(self, request_id: str, reason: str = "no API key"):
        """Log when using mock LLM response."""
        self.logger.warning(f"[LLM] Using mock response for {request_id} ({reason})")


# Initialize default logger on import
default_logger = get_logger("app")
request_logger = RequestLogger(get_logger("app.http"))
llm_logger = LLMLogger(get_logger("app.llm"))
