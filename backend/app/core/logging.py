"""
Structured Logging Configuration
Configures standard logging output format and levels for the FastAPI backend.
"""

import logging
import sys


def setup_logging(debug: bool = True) -> None:
    """Configures root logger with clean, human-readable timestamps and log levels."""
    log_level = logging.DEBUG if debug else logging.INFO

    logging_format = (
        "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s"
    )

    logging.basicConfig(
        level=log_level,
        format=logging_format,
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True
    )

    # Silence overly verbose third-party loggers in debug mode
    logging.getLogger("uvicorn.access").setLevel(logging.INFO)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
