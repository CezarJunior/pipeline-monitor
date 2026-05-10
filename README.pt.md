[English](./README.md) · **Português**

# AI Pipeline Monitor

> Sistema autônomo de monitoramento de pipelines de dados usando LangGraph, LlamaIndex e Groq — detecta anomalias, consulta runbooks e gera diagnósticos com IA. Totalmente gratuito.

## Arquitetura

```
Entrada JSON de Métricas
        │
┌───────▼──────────────────────────────────────────┐
│              LangGraph State Machine              │
│                                                   │
│  [Collector]   Parseia e valida métricas          │
│       │                                           │
│  [Detector]    Z-score + IQR + Thresholds         │
│       │                                           │
│  [Router] ──── sem anomalias ──► [Reporter]       │
│       │                                           │
│  [Knowledge]   Consulta runbooks (LlamaIndex)     │
│       │                                           │
│  [Diagnoser]   Análise de causa raiz (Groq LLM)  │
│       │                                           │
│  [Alerter]     Classificação de severidade        │
│       │                                           │
│  [Reporter]    Relatório de saúde estruturado     │
└───────────────────────────────────────────────────┘
        │
 Relatório Markdown + Alertas + Health Score
```

## Funcionalidades

| Funcionalidade | Detalhe |
|---|---|
| Detecção de Anomalias | Z-score, IQR e thresholds estáticos |
| Knowledge Base | LlamaIndex VectorStoreIndex com embeddings BGE-small locais |
| LLM | Groq llama-3.3-70b-versatile (gratuito) |
| Orquestração | LangGraph StateGraph com roteamento condicional |
| Interface | Gradio 5 — 2 abas: Monitor + Histórico |
| Degradação Graciosa | Diagnóstico baseado em regras sem API key |
| Custo | R$0 — embeddings locais + Groq free tier |

## Início Rápido

```bash
git clone https://github.com/yourusername/pipeline-monitor
cd pipeline-monitor
pip install -r requirements.txt
cp .env.example .env
# Edite .env: GROQ_API_KEY=sua_chave
python app.py
```

## Tech Stack

- **LangGraph** — workflow stateful com roteamento condicional
- **LlamaIndex** — base de conhecimento de runbooks com embeddings locais
- **Groq** — inferência LLM gratuita (llama-3.3-70b)
- **HuggingFace Sentence Transformers** — embeddings locais (sem custo de API)
- **Gradio 5** — dashboard reativo
- **Pydantic v2** — validação de dados

## Licença

MIT
