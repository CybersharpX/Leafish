"""Logging helpers."""

from __future__ import annotations

import logging

_CONFIGURED = False


def configure_logging(level: int | str = logging.INFO) -> None:
    """Configure the ``leafish`` logger once."""
    global _CONFIGURED
    logger = logging.getLogger("leafish")
    if not _CONFIGURED:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        logger.addHandler(handler)
        _CONFIGURED = True
    logger.setLevel(
        level if isinstance(level, int) else logging.getLevelName(str(level).upper())
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"leafish.{name}")
