from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SAMPLES_DIR = DATA_DIR / "samples"
RUNBOOKS_DIR = SAMPLES_DIR / "runbooks"
INDEXES_DIR = PROJECT_ROOT / "indexes"

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = "llama-3.3-70b-versatile"
EMBED_MODEL = "BAAI/bge-small-en-v1.5"

# Static thresholds per metric (None = no threshold)
THRESHOLDS: dict = {
    "latency_ms":         {"warning": 500,  "critical": 1000},
    "error_rate":         {"warning": 0.05, "critical": 0.10},
    "throughput_rps":     {"warning": 10,   "critical": 5},    # lower = worse
    "cpu_usage":          {"warning": 0.80, "critical": 0.95},
    "memory_usage":       {"warning": 0.80, "critical": 0.95},
    "queue_depth":        {"warning": 1000, "critical": 5000},
    "lag_seconds":        {"warning": 300,  "critical": 900},
    "records_processed":  {"warning": None, "critical": None},
}

# Metrics where lower is worse (inverse threshold logic).
# Only include metrics that have non-None thresholds defined above.
INVERSE_METRICS = {"throughput_rps"}

Z_SCORE_THRESHOLD = 2.5
IQR_MULTIPLIER = 1.5
