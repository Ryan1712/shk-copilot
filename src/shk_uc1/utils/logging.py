"""
Logging Utilities (UC1)

This module provides consistent logging configuration across the UC1 project.
It ensures all steps log in a predictable format for debugging and audit.

Example usage::
    from shk_uc1.utils.logging import setup_logging
    setup_logging()
"""

from __future__ import annotations

import logging
import os


def setup_logging() -> None:
    """
    Configure Python logging for console output.

    Args:
        None

    Returns:
        None

    Raise:
        None
    """
    level = os.getenv("LOG_LEVEL", "INFO").upper().strip()
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )