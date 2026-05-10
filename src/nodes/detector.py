from __future__ import annotations
import logging
import math
from typing import Optional
from src.config import THRESHOLDS, INVERSE_METRICS, Z_SCORE_THRESHOLD, IQR_MULTIPLIER

logger = logging.getLogger(__name__)

SEVERITY_ORDER = {"ok": 0, "warning": 1, "critical": 2}


def _zscore(value: float, history: list[float]) -> Optional[float]:
    if len(history) < 3:
        return None
    mean = sum(history) / len(history)
    variance = sum((x - mean) ** 2 for x in history) / len(history)
    std = math.sqrt(variance)
    if std == 0:
        return 0.0
    return abs((value - mean) / std)


def _iqr_anomaly(value: float, history: list[float]) -> bool:
    if len(history) < 4:
        return False
    sorted_h = sorted(history)
    n = len(sorted_h)
    q1 = sorted_h[n // 4]
    q3 = sorted_h[(3 * n) // 4]
    iqr = q3 - q1
    lower = q1 - IQR_MULTIPLIER * iqr
    upper = q3 + IQR_MULTIPLIER * iqr
    return value < lower or value > upper


def _threshold_severity(name: str, value: float) -> str:
    spec = THRESHOLDS.get(name)
    if spec is None:
        return "ok"
    warn = spec.get("warning")
    crit = spec.get("critical")
    if name in INVERSE_METRICS:
        # lower is worse
        if crit is not None and value < crit:
            return "critical"
        if warn is not None and value < warn:
            return "warning"
    else:
        if crit is not None and value >= crit:
            return "critical"
        if warn is not None and value >= warn:
            return "warning"
    return "ok"


def detect_node(state: dict) -> dict:
    """Run anomaly detection on all metric points."""
    metric_points = state.get("metric_points", [])
    history = state.get("history", {})
    anomalies = []

    for mp in metric_points:
        name = mp["name"]
        value = mp["value"]
        unit = mp.get("unit", "")
        hist = history.get(name, [])

        best_severity = "ok"
        best_method = "threshold"
        best_message = f"{name} is within normal range"

        # Threshold check
        thresh_sev = _threshold_severity(name, value)
        if SEVERITY_ORDER.get(thresh_sev, 0) > SEVERITY_ORDER.get(best_severity, 0):
            best_severity = thresh_sev
            best_method = "threshold"
            spec = THRESHOLDS.get(name, {})
            if name in INVERSE_METRICS:
                limit = spec.get("critical") if thresh_sev == "critical" else spec.get("warning")
                best_message = f"{name} = {value}{unit} is below threshold {limit}{unit}"
            else:
                limit = spec.get("critical") if thresh_sev == "critical" else spec.get("warning")
                best_message = f"{name} = {value}{unit} exceeds threshold {limit}{unit}"

        # Z-score check
        z = _zscore(value, hist)
        if z is not None and z > Z_SCORE_THRESHOLD:
            z_sev = "critical" if z > Z_SCORE_THRESHOLD * 1.5 else "warning"
            if SEVERITY_ORDER.get(z_sev, 0) > SEVERITY_ORDER.get(best_severity, 0):
                best_severity = z_sev
                best_method = "zscore"
                best_message = f"{name} = {value}{unit} (Z-score: {z:.2f}, threshold: {Z_SCORE_THRESHOLD})"

        # IQR check
        if _iqr_anomaly(value, hist):
            iqr_sev = "warning"
            if SEVERITY_ORDER.get(iqr_sev, 0) > SEVERITY_ORDER.get(best_severity, 0):
                best_severity = iqr_sev
                best_method = "iqr"
                best_message = f"{name} = {value}{unit} is an IQR outlier"

        if best_severity != "ok":
            anomalies.append({
                "metric_name": name,
                "value": value,
                "unit": unit,
                "severity": best_severity,
                "method": best_method,
                "message": best_message,
            })

    # Health score: start at 100, deduct per anomaly
    health = 100.0
    for a in anomalies:
        health -= 30 if a["severity"] == "critical" else 15
    health = max(0.0, health)

    trace_msg = f"🔍 Detected {len(anomalies)} anomalies — health score: {health:.1f}/100"
    logger.info("[Detector] %s", trace_msg)
    return {
        "anomalies": anomalies,
        "health_score": health,
        "trace": [trace_msg],
    }
