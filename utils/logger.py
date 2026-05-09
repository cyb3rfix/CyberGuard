"""Centralized logging setup using loguru with rotating file output."""

import sys
from pathlib import Path
from loguru import logger

_initialized = False


def setup_logger(log_dir: Path | None = None) -> None:
    """Configure loguru sinks: stderr + rotating file.

    Args:
        log_dir: Directory for log files. Defaults to data/logs/ relative to project root.
    """
    global _initialized
    if _initialized:
        return

    if log_dir is None:
        base = Path(__file__).resolve().parent.parent
        log_dir = base / "data" / "logs"

    log_dir.mkdir(parents=True, exist_ok=True)

    logger.remove()

    logger.add(
        sys.stderr,
        level="INFO",
        format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> — <level>{message}</level>",
        colorize=True,
    )

    logger.add(
        log_dir / "cyberguard_{time:YYYY-MM-DD}.log",
        level="DEBUG",
        rotation="10 MB",
        retention="7 days",
        compression="zip",
        encoding="utf-8",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{line} — {message}",
    )

    _initialized = True


setup_logger()

__all__ = ["logger", "setup_logger"]
