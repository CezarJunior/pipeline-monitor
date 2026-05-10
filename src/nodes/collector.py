from __future__ import annotations
import logging
from src.utils.metrics import MetricPoint

logger = logging.getLogger(__name__)


def collect_node(state: dict) -> dict:
    """Parse raw_input into structured MetricPoint list."""
    raw = state.get("raw_input", {})
    metrics_raw = raw.get("metrics", [])
    points = []
    for m in metrics_raw:
        try:
            points.append(MetricPoint(
                name=m["name"],
                value=float(m["value"]),
                unit=m.get("unit", ""),
            ).model_dump())
        except Exception as e:
            logger.warning("Skipping malformed metric %s: %s", m, e)

    logger.info("[Collector] Parsed %d metrics", len(points))
    return {
        "metric_points": points,
        "trace": [f"📥 Collected {len(points)} metrics from '{state['pipeline_name']}'"],
    }
