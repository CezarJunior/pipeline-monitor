from unittest.mock import patch


def test_full_graph_healthy():
    from src.graph.monitor_graph import monitor_pipeline
    with patch("src.nodes.diagnoser.GROQ_API_KEY", ""):
        result = monitor_pipeline({
            "pipeline_name": "test-healthy",
            "metrics": [
                {"name": "latency_ms",  "value": 100, "unit": "ms"},
                {"name": "error_rate",  "value": 0.01},
                {"name": "throughput_rps", "value": 500},
            ]
        })
    assert result["health_score"] == 100.0
    assert result["anomalies"] == []
    assert "report" in result
    assert len(result["report"]) > 0


def test_full_graph_anomaly():
    from src.graph.monitor_graph import monitor_pipeline
    with patch("src.nodes.diagnoser.GROQ_API_KEY", ""):
        result = monitor_pipeline({
            "pipeline_name": "test-anomaly",
            "metrics": [
                {"name": "latency_ms",  "value": 1500, "unit": "ms"},
                {"name": "error_rate",  "value": 0.20},
            ]
        })
    assert result["health_score"] < 100
    assert len(result["anomalies"]) >= 1
    assert len(result["alerts"]) >= 1
    assert "Critical" in result["report"] or "Warning" in result["report"]
