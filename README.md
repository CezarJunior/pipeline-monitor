---
title: AI Pipeline Monitor
emoji: 📊
colorFrom: green
colorTo: indigo
sdk: gradio
sdk_version: "5.29.0"
app_file: app.py
pinned: false
python_version: "3.10"
---

**English** · [Português](./README.pt.md)

# AI Pipeline Monitor

> An autonomous data pipeline monitoring system using LangGraph, LlamaIndex, and Groq — detecting anomalies, querying runbooks, and generating AI-powered diagnoses. Powered entirely by free services.

## Architecture

```
Metrics JSON Input
        │
┌───────▼──────────────────────────────────────────┐
│               LangGraph State Machine             │
│                                                   │
│  [Collector]   Parse & validate metrics           │
│       │                                           │
│  [Detector]    Z-score + IQR + Threshold checks   │
│       │                                           │
│  [Router] ──── no anomalies ──► [Reporter]        │
│       │                                           │
│  [Knowledge]   LlamaIndex runbook query           │
│       │                                           │
│  [Diagnoser]   Groq LLM root-cause analysis       │
│       │                                           │
│  [Alerter]     Severity classification + alerts   │
│       │                                           │
│  [Reporter]    Structured health report           │
└───────────────────────────────────────────────────┘
        │
 Markdown Health Report + Alerts + Health Score
```

## Features

| Feature | Detail |
|---------|--------|
| Anomaly Detection | Z-score, IQR, and static threshold methods |
| Knowledge Base | LlamaIndex VectorStoreIndex with local BGE-small embeddings |
| LLM | Groq llama-3.3-70b-versatile (free tier) |
| Orchestration | LangGraph StateGraph with conditional routing |
| UI | Gradio 5 — 2 tabs: Monitor + History |
| Graceful Degradation | Rule-based fallback diagnosis when no API key |
| Cost | $0 — local embeddings + Groq free tier |

## Quickstart

```bash
git clone https://github.com/cezarwithzed/pipeline-monitor
cd pipeline-monitor
pip install -r requirements.txt
cp .env.example .env
# Edit .env: GROQ_API_KEY=your_key
python app.py
```

## Project Structure

```
pipeline-monitor/
├── app.py
├── requirements.txt
├── src/
│   ├── config.py
│   ├── graph/
│   │   ├── state.py          # PipelineState TypedDict
│   │   └── monitor_graph.py  # LangGraph StateGraph
│   ├── nodes/
│   │   ├── collector.py      # Metrics ingestion
│   │   ├── detector.py       # Anomaly detection
│   │   ├── knowledge.py      # LlamaIndex runbook query
│   │   ├── diagnoser.py      # Groq LLM diagnosis
│   │   ├── alerter.py        # Alert generation
│   │   └── reporter.py       # Report assembly
│   ├── knowledge/
│   │   └── runbook_index.py  # LlamaIndex wrapper
│   └── utils/
│       ├── metrics.py        # Pydantic models
│       └── formatters.py     # Report formatter
├── data/samples/
│   ├── metrics_normal.json
│   ├── metrics_anomaly.json
│   └── runbooks/             # .txt files indexed by LlamaIndex
└── tests/                    # pytest suite
```

## Tech Stack

- **LangGraph** — stateful workflow with conditional routing
- **LlamaIndex** — runbook knowledge base with local embeddings
- **Groq** — free LLM inference (llama-3.3-70b)
- **HuggingFace Sentence Transformers** — local embeddings (no API cost)
- **Gradio 5** — reactive dashboard UI
- **Pydantic v2** — data validation

## License

MIT
