from src.nodes.collector import collect_node


def test_collect_valid_metrics():
    state = {
        "pipeline_name": "test",
        "raw_input": {
            "metrics": [
                {"name": "latency_ms", "value": 100, "unit": "ms"},
                {"name": "error_rate", "value": 0.01},
            ]
        }
    }
    result = collect_node(state)
    assert len(result["metric_points"]) == 2
    assert result["metric_points"][0]["name"] == "latency_ms"


def test_collect_skips_malformed():
    state = {
        "pipeline_name": "test",
        "raw_input": {
            "metrics": [
                {"name": "latency_ms", "value": 100},
                {"bad": "metric"},  # missing name/value
            ]
        }
    }
    result = collect_node(state)
    assert len(result["metric_points"]) == 1


def test_collect_empty():
    state = {"pipeline_name": "test", "raw_input": {"metrics": []}}
    result = collect_node(state)
    assert result["metric_points"] == []
