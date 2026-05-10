from __future__ import annotations
import logging
from src.config import GROQ_API_KEY, GROQ_MODEL

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a senior data engineering SRE. Analyze the pipeline anomalies and knowledge context, then provide a concise diagnosis (3-5 bullet points) explaining:
- Root cause hypothesis
- Likely impact on downstream systems
- Immediate action recommendations
Be direct, technical, and actionable. Use bullet points."""


def diagnose_node(state: dict) -> dict:
    """Generate LLM diagnosis for detected anomalies."""
    anomalies = state.get("anomalies", [])
    if not anomalies:
        return {"diagnosis": "", "trace": ["🤖 No anomalies to diagnose"]}

    if not GROQ_API_KEY:
        fallback = _deterministic_diagnosis(anomalies)
        return {"diagnosis": fallback, "trace": ["🤖 Diagnosis generated (no API key — rule-based)"]}

    try:
        from langchain_groq import ChatGroq
        from langchain_core.messages import SystemMessage, HumanMessage

        anomaly_text = "\n".join(
            f"- {a['metric_name']}: {a['value']} {a.get('unit','')} [{a['severity'].upper()}] — {a['message']}"
            for a in anomalies
        )
        context = state.get("knowledge_context", "")
        user_msg = f"Pipeline: {state['pipeline_name']}\n\nAnomalies:\n{anomaly_text}"
        if context:
            user_msg += f"\n\nRunbook Context:\n{context[:800]}"

        llm = ChatGroq(api_key=GROQ_API_KEY, model=GROQ_MODEL, temperature=0.3)
        response = llm.invoke([SystemMessage(content=_SYSTEM_PROMPT), HumanMessage(content=user_msg)])
        diagnosis = response.content.strip()
        logger.info("[Diagnoser] Generated diagnosis (%d chars)", len(diagnosis))
        return {"diagnosis": diagnosis, "trace": ["🤖 AI diagnosis generated (Groq LLM)"]}
    except Exception as e:
        logger.warning("[Diagnoser] LLM call failed: %s", e)
        fallback = _deterministic_diagnosis(anomalies)
        return {"diagnosis": fallback, "trace": [f"🤖 Diagnosis fallback (LLM error: {e})"]}


def _deterministic_diagnosis(anomalies: list) -> str:
    lines = ["**Rule-based diagnosis:**\n"]
    for a in anomalies:
        name = a["metric_name"]
        sev = a["severity"]
        val = a["value"]
        if "latency" in name:
            lines.append(f"- ⚠️ High latency ({val}) may indicate resource contention or slow downstream dependency.")
        elif "error_rate" in name:
            lines.append(f"- 🔴 Error rate {val:.1%} suggests upstream failures or data quality issues.")
        elif "throughput" in name:
            lines.append(f"- ⚠️ Low throughput ({val} rps) may indicate consumer lag or producer slowdown.")
        elif "queue" in name or "lag" in name:
            lines.append(f"- 🔴 Queue/lag metric {name} = {val} indicates consumer is falling behind.")
        elif "cpu" in name or "memory" in name:
            lines.append(f"- ⚠️ Resource pressure: {name} = {val:.0%} — consider scaling or optimizing.")
        else:
            lines.append(f"- [{sev.upper()}] {name} = {val} is anomalous. Review recent deployments and upstream data sources.")
    lines.append("\n**Recommended action:** Check pipeline logs, review recent changes, and verify upstream data sources.")
    return "\n".join(lines)
