from __future__ import annotations
import logging
import threading
from langgraph.graph import StateGraph, END
from src.graph.state import PipelineState

logger = logging.getLogger(__name__)

_compiled_graph = None
_graph_lock = threading.Lock()


def _has_anomalies(state: PipelineState) -> str:
    if state.get("anomalies"):
        return "knowledge"
    return "report"


def build_graph():
    from src.nodes.collector import collect_node
    from src.nodes.detector import detect_node
    from src.nodes.knowledge import knowledge_node
    from src.nodes.diagnoser import diagnose_node
    from src.nodes.alerter import alert_node
    from src.nodes.reporter import report_node

    g = StateGraph(PipelineState)
    g.add_node("collect",   collect_node)
    g.add_node("detect",    detect_node)
    g.add_node("knowledge", knowledge_node)
    g.add_node("diagnose",  diagnose_node)
    g.add_node("alert",     alert_node)
    g.add_node("report",    report_node)

    g.set_entry_point("collect")
    g.add_edge("collect", "detect")
    g.add_conditional_edges("detect", _has_anomalies, {
        "knowledge": "knowledge",
        "report":    "report",
    })
    g.add_edge("knowledge", "diagnose")
    g.add_edge("diagnose",  "alert")
    g.add_edge("alert",     "report")
    g.add_edge("report", END)

    return g.compile()


def get_graph():
    """Return the compiled LangGraph, building it once. Thread-safe."""
    global _compiled_graph
    if _compiled_graph is None:
        with _graph_lock:
            if _compiled_graph is None:
                _compiled_graph = build_graph()
    return _compiled_graph


def monitor_pipeline(raw_input: dict) -> dict:
    graph = get_graph()
    initial: PipelineState = {
        "pipeline_name": raw_input.get("pipeline_name", "unknown"),
        "raw_input": raw_input,
        "metric_points": [],
        "history": raw_input.get("history", {}),
        "anomalies": [],
        "alerts": [],
        "health_score": 100.0,
        "knowledge_context": "",
        "diagnosis": "",
        "report": "",
        "trace": ["Pipeline monitor started"],
    }
    result = graph.invoke(initial)
    return result
