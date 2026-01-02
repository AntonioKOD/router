"""Structured logging setup for the router application."""

import logging
import sys
from pathlib import Path
from typing import Optional


def setup_logger(
    name: str = "geo_router",
    log_file: Optional[Path] = None,
    level: int = logging.INFO,
) -> logging.Logger:
    """
    Set up structured logging with both file and console handlers.

    Args:
        name: Logger name
        log_file: Path to log file (defaults to .router/router.log)
        level: Logging level

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid duplicate handlers if logger already configured
    if logger.handlers:
        return logger

    # Create formatter
    formatter = logging.Formatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler (if log_file specified)
    if log_file:
        log_file = Path(log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str = "geo_router", router_dir: Optional[Path] = None) -> logging.Logger:
    """
    Get or create a logger instance.

    Args:
        name: Logger name (typically module name)
        router_dir: Directory for log file (defaults to .router/router.log)

    Returns:
        Logger instance
    """
    if router_dir is None:
        project_dir = Path(__file__).parent.parent.parent
        router_dir = project_dir / ".router"

    router_dir = Path(router_dir)
    log_file = router_dir / "router.log"

    return setup_logger(name=name, log_file=log_file)
