from __future__ import annotations
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class MetricPoint(BaseModel):
    name: str
    value: float
    unit: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class PipelineSnapshot(BaseModel):
    pipeline_name: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    metrics: List[MetricPoint]
    history: Dict[str, List[float]] = Field(default_factory=dict)


class AnomalyResult(BaseModel):
    metric_name: str
    value: float
    severity: str   # "ok" | "warning" | "critical"
    method: str     # "threshold" | "zscore" | "iqr"
    message: str
    unit: str = ""


class Alert(BaseModel):
    id: str
    pipeline: str
    severity: str   # "ok" | "warning" | "critical"
    title: str
    description: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    affected_metrics: List[str] = Field(default_factory=list)
    recommendation: str = ""
