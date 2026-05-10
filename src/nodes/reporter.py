from __future__ import annotations
import logging
from src.utils.formatters import format_report

logger = logging.getLogger(__name__)


def report_node(state: dict) -> dict:
    """Assemble the final markdown report."""
    report = format_report(state)
    logger.info("[Reporter] Report assembled (%d chars)", len(report))
    return {
        "report": report,
        "trace": ["📄 Report assembled"],
    }
