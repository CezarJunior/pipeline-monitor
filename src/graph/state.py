from __future__ import annotations
import operator
from typing import Annotated, TypedDict, Any


class PipelineState(TypedDict):
    pipeline_name: str
    raw_input: dict                                    # raw JSON payload
    metric_points: list                                # list of MetricPoint dicts
    history: dict                                      # metric_name → list[float]
    anomalies: Annotated[list, operator.add]           # AnomalyResult dicts
    alerts: Annotated[list, operator.add]              # Alert dicts
    health_score: float
    knowledge_context: str
    diagnosis: str
    report: str
    trace: Annotated[list, operator.add]
    error: str
