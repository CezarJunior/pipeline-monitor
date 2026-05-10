from __future__ import annotations

SEVERITY_EMOJI = {"ok": "✅", "warning": "🟡", "critical": "🔴"}
HEALTH_EMOJI = {range(0, 50): "🔴", range(50, 75): "🟡", range(75, 101): "✅"}


def _health_emoji(score: float) -> str:
    s = int(score)
    for r, e in HEALTH_EMOJI.items():
        if s in r:
            return e
    return "✅"


def format_report(state: dict) -> str:
    pipeline = state.get("pipeline_name", "Unknown")
    score = state.get("health_score", 100.0)
    anomalies = state.get("anomalies", [])
    alerts = state.get("alerts", [])
    diagnosis = state.get("diagnosis", "")
    knowledge_context = state.get("knowledge_context", "")

    lines = [
        f"# Pipeline Health Report — {pipeline}",
        f"**Health Score:** {score:.1f}/100  {_health_emoji(score)}",
        "",
    ]

    if anomalies:
        lines.append("## Detected Anomalies")
        for a in anomalies:
            emoji = SEVERITY_EMOJI.get(a.get("severity", "ok"), "")
            lines.append(f"- {emoji} **{a['metric_name']}** = {a['value']} {a.get('unit','')}  _{a['message']}_")
        lines.append("")

    if alerts:
        lines.append("## Active Alerts")
        for al in alerts:
            emoji = SEVERITY_EMOJI.get(al.get("severity", "ok"), "")
            lines.append(f"### {emoji} [{al['severity'].upper()}] {al['title']}")
            lines.append(al["description"])
            if al.get("recommendation"):
                lines.append(f"**Recommendation:** {al['recommendation']}")
            lines.append("")

    if diagnosis:
        lines.append("## AI Diagnosis")
        lines.append(diagnosis)
        lines.append("")

    if knowledge_context:
        lines.append("## Runbook Context")
        truncated = knowledge_context[:500]
        suffix = "..." if len(knowledge_context) > 500 else ""
        lines.append(f"> {truncated}{suffix}")
        lines.append("")

    if not anomalies:
        lines.append("## Status")
        lines.append("✅ All metrics within normal range. No anomalies detected.")

    return "\n".join(lines)
