from __future__ import annotations
import json
import logging
import threading
import gradio as gr
from src.config import GROQ_API_KEY

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_history: list[dict] = []
_history_lock = threading.Lock()
MAX_HISTORY = 100

SAMPLE_NORMAL = {
    "pipeline_name": "etl-sales-pipeline",
    "metrics": [
        {"name": "latency_ms",        "value": 120,  "unit": "ms"},
        {"name": "error_rate",        "value": 0.01, "unit": "%"},
        {"name": "throughput_rps",    "value": 850,  "unit": "rps"},
        {"name": "records_processed", "value": 50000,"unit": "records"},
        {"name": "cpu_usage",         "value": 0.45, "unit": "%"},
        {"name": "memory_usage",      "value": 0.52, "unit": "%"},
        {"name": "queue_depth",       "value": 120,  "unit": "msgs"},
    ],
    "history": {
        "latency_ms":     [100,115,108,122,118,130,95],
        "error_rate":     [0.008,0.010,0.012,0.009,0.011,0.007,0.010],
        "throughput_rps": [820,870,840,860,810,830,855],
    }
}

SAMPLE_ANOMALY = {
    "pipeline_name": "etl-sales-pipeline",
    "metrics": [
        {"name": "latency_ms",        "value": 1250, "unit": "ms"},
        {"name": "error_rate",        "value": 0.18, "unit": "%"},
        {"name": "throughput_rps",    "value": 3,    "unit": "rps"},
        {"name": "records_processed", "value": 1200, "unit": "records"},
        {"name": "cpu_usage",         "value": 0.97, "unit": "%"},
        {"name": "memory_usage",      "value": 0.91, "unit": "%"},
        {"name": "queue_depth",       "value": 8500, "unit": "msgs"},
        {"name": "lag_seconds",       "value": 1200, "unit": "s"},
    ],
    "history": {
        "latency_ms":     [100,115,108,122,118,130,95],
        "error_rate":     [0.008,0.010,0.012,0.009,0.011,0.007,0.010],
        "throughput_rps": [820,870,840,860,810,830,855],
    }
}


def _health_color(score: float) -> str:
    if score >= 75:
        return "✅ Healthy"
    if score >= 50:
        return "🟡 Degraded"
    return "🔴 Critical"


def run_monitor(json_input: str) -> tuple[str, str, str]:
    """Run the pipeline monitor graph."""
    if not json_input.strip():
        return "⚠️ Please provide JSON input or load a sample.", "", ""
    try:
        payload = json.loads(json_input)
    except json.JSONDecodeError as e:
        return f"❌ Invalid JSON: {e}", "", ""

    try:
        from src.graph.monitor_graph import monitor_pipeline
        result = monitor_pipeline(payload)
    except Exception as e:
        logger.exception("Monitor failed")
        return f"❌ Monitor error: {e}", "", ""

    report = result.get("report", "No report generated.")
    score = result.get("health_score", 100.0)
    alerts = result.get("alerts", [])
    trace = result.get("trace", [])

    status = f"**{_health_color(score)}** — Score: {score:.1f}/100 | Anomalies: {len(result.get('anomalies',[]))} | Alerts: {len(alerts)}"
    trace_text = "\n".join(trace)

    with _history_lock:
        _history.append({
            "pipeline": result.get("pipeline_name", "unknown"),
            "score": score,
            "anomalies": len(result.get("anomalies", [])),
            "alerts": len(alerts),
            "report": report,
        })
        # Cap history to avoid unbounded memory growth
        if len(_history) > MAX_HISTORY:
            del _history[:-MAX_HISTORY]

    return report, status, trace_text


def load_sample(kind: str) -> str:
    payload = SAMPLE_NORMAL if kind == "normal" else SAMPLE_ANOMALY
    return json.dumps(payload, indent=2)


def get_history_md() -> str:
    with _history_lock:
        snapshot = list(_history)
    if not snapshot:
        return "_No monitoring runs yet._"
    lines = ["| Pipeline | Score | Anomalies | Alerts |", "|---|---|---|---|"]
    for h in reversed(snapshot[-20:]):
        emoji = "✅" if h["score"] >= 75 else ("🟡" if h["score"] >= 50 else "🔴")
        lines.append(f"| {h['pipeline']} | {emoji} {h['score']:.1f} | {h['anomalies']} | {h['alerts']} |")
    return "\n".join(lines)


def build_ui() -> gr.Blocks:
    api_warn = "" if GROQ_API_KEY else "\n\n> ⚠️ **GROQ_API_KEY not set** — AI diagnosis will use rule-based fallback."

    with gr.Blocks(title="AI Pipeline Monitor", theme=gr.themes.Soft()) as demo:
        gr.Markdown(f"# 🔍 AI Pipeline Monitor{api_warn}")

        with gr.Tabs():
            # ── Tab 1: Monitor ─────────────────────────────────────
            with gr.TabItem("📊 Monitor"):
                with gr.Row():
                    with gr.Column(scale=1):
                        json_input = gr.Textbox(
                            label="Pipeline Metrics (JSON)",
                            lines=20,
                            placeholder='{"pipeline_name": "my-pipeline", "metrics": [...]}',
                        )
                        with gr.Row():
                            btn_normal  = gr.Button("Load Normal Sample",  variant="secondary")
                            btn_anomaly = gr.Button("Load Anomaly Sample", variant="primary")
                        run_btn = gr.Button("▶ Run Monitor", variant="primary")

                    with gr.Column(scale=2):
                        status_out = gr.Markdown(label="Status")
                        report_out = gr.Markdown(label="Health Report")
                        trace_out  = gr.Textbox(label="Execution Trace", lines=8, interactive=False)

                btn_normal.click(fn=lambda: load_sample("normal"),  outputs=json_input)
                btn_anomaly.click(fn=lambda: load_sample("anomaly"), outputs=json_input)
                run_btn.click(fn=run_monitor, inputs=json_input, outputs=[report_out, status_out, trace_out])

            # ── Tab 2: History ──────────────────────────────────────
            with gr.TabItem("📋 History"):
                refresh_btn = gr.Button("🔄 Refresh")
                history_out = gr.Markdown()
                refresh_btn.click(fn=get_history_md, outputs=history_out)
                demo.load(fn=get_history_md, outputs=history_out)

    return demo


if __name__ == "__main__":
    app = build_ui()
    app.launch(server_name="0.0.0.0", server_port=7860)
