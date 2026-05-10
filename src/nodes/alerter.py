from __future__ import annotations
import hashlib
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


def alert_node(state: dict) -> dict:
    """Generate structured alerts from anomalies."""
    anomalies = state.get("anomalies", [])
    pipeline = state.get("pipeline_name", "unknown")
    if not anomalies:
        return {"alerts": [], "trace": ["🔔 No alerts generated"]}

    # Group by severity
    critical = [a for a in anomalies if a["severity"] == "critical"]
    warning  = [a for a in anomalies if a["severity"] == "warning"]

    alerts = []
    ts = datetime.now(timezone.utc).isoformat()

    if critical:
        alert_id = hashlib.md5(f"{pipeline}-critical-{ts}".encode()).hexdigest()[:8]
        metrics = [a["metric_name"] for a in critical]
        alerts.append({
            "id": alert_id,
            "pipeline": pipeline,
            "severity": "critical",
            "title": f"Critical anomalies in {pipeline} ({len(critical)} metrics)",
            "description": "\n".join(f"- {a['metric_name']}: {a['message']}" for a in critical),
            "timestamp": ts,
            "affected_metrics": metrics,
            "recommendation": "Immediate investigation required. Check pipeline logs and upstream sources.",
        })

    if warning:
        alert_id = hashlib.md5(f"{pipeline}-warning-{ts}".encode()).hexdigest()[:8]
        metrics = [a["metric_name"] for a in warning]
        alerts.append({
            "id": alert_id,
            "pipeline": pipeline,
            "severity": "warning",
            "title": f"Warning anomalies in {pipeline} ({len(warning)} metrics)",
            "description": "\n".join(f"- {a['metric_name']}: {a['message']}" for a in warning),
            "timestamp": ts,
            "affected_metrics": metrics,
            "recommendation": "Monitor closely. May escalate to critical if trend continues.",
        })

    logger.info("[Alerter] Generated %d alerts", len(alerts))
    return {
        "alerts": alerts,
        "trace": [f"🔔 Generated {len(alerts)} alert(s) ({len(critical)} critical, {len(warning)} warning)"],
    }
