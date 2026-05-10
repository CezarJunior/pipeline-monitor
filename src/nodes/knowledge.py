from __future__ import annotations
import logging

logger = logging.getLogger(__name__)


def knowledge_node(state: dict) -> dict:
    """Query runbook knowledge base for anomaly context."""
    anomalies = state.get("anomalies", [])
    if not anomalies:
        return {"knowledge_context": "", "trace": ["📚 No anomalies — knowledge query skipped"]}

    # Build query from top anomaly
    top = max(anomalies, key=lambda a: {"critical": 2, "warning": 1, "ok": 0}.get(a["severity"], 0))
    query = f"How to handle {top['metric_name']} anomaly: {top['message']}"

    try:
        from src.knowledge.runbook_index import get_runbook_index
        idx = get_runbook_index()
        retriever = idx.get_retriever(top_k=3)
        if retriever is None:
            logger.warning("[Knowledge] Index empty, skipping query")
            return {"knowledge_context": "", "trace": ["Knowledge base empty — no runbook context"]}
        nodes = retriever.retrieve(query)
        # Concatenate top chunks directly — no LLM synthesis needed
        chunks = [n.get_text() for n in nodes if n.get_text().strip()]
        context = "\n\n---\n\n".join(chunks[:2])  # top 2 chunks, avoid token bloat
        logger.info("[Knowledge] Retrieved %d chunks (%d chars)", len(chunks), len(context))
        return {
            "knowledge_context": context,
            "trace": [f"Retrieved runbook context for '{top['metric_name']}' ({len(chunks)} chunks)"],
        }
    except Exception as e:
        logger.warning("[Knowledge] Query failed: %s", e)
        return {"knowledge_context": "", "trace": [f"Knowledge query failed: {e}"]}
