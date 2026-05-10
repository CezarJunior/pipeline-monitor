import pytest
from src.nodes.detector import detect_node


def _state(metrics: list, history: dict = None) -> dict:
    return {
        "pipeline_name": "test-pipeline",
        "metric_points": metrics,
        "history": history or {},
    }


def test_no_anomalies_healthy():
    metrics = [
        {"name": "latency_ms", "value": 100, "unit": "ms"},
        {"name": "error_rate", "value": 0.01, "unit": "ratio"},
        {"name": "throughput_rps", "value": 500, "unit": "rps"},
    ]
    result = detect_node(_state(metrics))
    assert result["health_score"] == 100.0
    assert result["anomalies"] == []


def test_critical_latency():
    metrics = [{"name": "latency_ms", "value": 1500, "unit": "ms"}]
    result = detect_node(_state(metrics))
    assert len(result["anomalies"]) == 1
    assert result["anomalies"][0]["severity"] == "critical"
    assert result["health_score"] < 100


def test_warning_latency():
    metrics = [{"name": "latency_ms", "value": 600, "unit": "ms"}]
    result = detect_node(_state(metrics))
    assert len(result["anomalies"]) == 1
    assert result["anomalies"][0]["severity"] == "warning"


def test_inverse_metric_low_throughput():
    metrics = [{"name": "throughput_rps", "value": 3, "unit": "rps"}]
    result = detect_node(_state(metrics))
    assert len(result["anomalies"]) == 1
    assert result["anomalies"][0]["severity"] == "critical"


def test_zscore_anomaly():
    history = {"latency_ms": [100, 105, 102, 98, 103, 101, 99]}
    metrics = [{"name": "latency_ms", "value": 900, "unit": "ms"}]
    result = detect_node(_state(metrics, history))
    assert len(result["anomalies"]) >= 1


def test_health_score_decreases_with_anomalies():
    metrics = [
        {"name": "latency_ms",  "value": 1500, "unit": "ms"},
        {"name": "error_rate",  "value": 0.20, "unit": "ratio"},
        {"name": "cpu_usage",   "value": 0.99, "unit": "ratio"},
    ]
    result = detect_node(_state(metrics))
    assert result["health_score"] < 50
