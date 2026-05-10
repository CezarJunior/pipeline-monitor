# Code Review — pipeline-monitor

## Summary

Total: **2 Critical, 6 Warning, 5 Info**

Reviewed 17 files. The overall architecture is sound: LangGraph state mutations are correct (nodes return new dicts, not mutations), the Gradio 5 API is used correctly, and the Groq fallback path is properly guarded. The most serious issues are thread-safety problems in module-level singletons that will manifest under Gradio's concurrent request handling.

---

## Findings

---

### [CRITICAL] RunbookIndex singleton not thread-safe — concurrent builds corrupt the vector index

**File:** `src/knowledge/runbook_index.py:99-105`

**Issue:** `get_runbook_index()` uses a module-level singleton with an unguarded double-check assignment. Under Gradio's threaded event loop, two simultaneous requests can both see `_runbook_index_instance is None`, both construct a `RunbookIndex`, and both call `build_from_samples()`. This results in all runbook documents being indexed twice (duplicate vectors, wrong `_doc_count`), the `save()` call racing to write `docstore.json`, and persistent index corruption on disk. Unlike the graph singleton, the RunbookIndex has stateful side effects that cannot be safely duplicated.

```python
# Current (broken under concurrency):
def get_runbook_index() -> RunbookIndex:
    global _runbook_index_instance
    if _runbook_index_instance is None:
        _runbook_index_instance = RunbookIndex()
        if _runbook_index_instance.is_empty():
            _runbook_index_instance.build_from_samples()
    return _runbook_index_instance

# Fix: use a threading lock
import threading
_runbook_index_lock = threading.Lock()

def get_runbook_index() -> RunbookIndex:
    global _runbook_index_instance
    if _runbook_index_instance is None:
        with _runbook_index_lock:
            if _runbook_index_instance is None:   # double-checked inside lock
                instance = RunbookIndex()
                if instance.is_empty():
                    instance.build_from_samples()
                _runbook_index_instance = instance
    return _runbook_index_instance
```

---

### [CRITICAL] `RUNBOOKS_DIR.iterdir()` raises `FileNotFoundError` when directory is absent

**File:** `src/knowledge/runbook_index.py:45`

**Issue:** `build_from_samples()` calls `RUNBOOKS_DIR.iterdir()` with no existence check. If the `data/samples/runbooks/` directory has not been created (fresh clone, HF Spaces first deploy), this raises `FileNotFoundError`. Although `knowledge_node` wraps its call in a broad `except Exception`, the `RunbookIndex.__init__` does not — so if `build_from_samples()` is ever called directly or from a context without that guard, the process crashes. More practically, the `FileNotFoundError` is silently swallowed by `knowledge_node` with only a log warning, giving no actionable feedback.

```python
# Fix: guard with an existence check and log clearly
def build_from_samples(self) -> int:
    if not RUNBOOKS_DIR.exists():
        logger.info("[RunbookIndex] Runbooks directory not found: %s — skipping", RUNBOOKS_DIR)
        return 0
    files = [p for p in RUNBOOKS_DIR.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED]
    ...
```

---

### [WARNING] `_compiled_graph` singleton not thread-safe

**File:** `src/graph/monitor_graph.py:47-51`

**Issue:** Same unguarded double-check pattern as the runbook index. Two concurrent Gradio requests can both read `_compiled_graph is None` and both call `build_graph()`. While `build_graph()` is deterministic and the compiled graph object is stateless, the duplicate construction wastes significant time (LangGraph graph compilation is not trivial) and, depending on LangGraph's internal state during compilation, may cause unpredictable behavior.

```python
import threading
_graph_lock = threading.Lock()

def get_graph():
    global _compiled_graph
    if _compiled_graph is None:
        with _graph_lock:
            if _compiled_graph is None:
                _compiled_graph = build_graph()
    return _compiled_graph
```

---

### [WARNING] `_history` list in `app.py` is unbounded and not thread-safe

**File:** `app.py:10, 82-88`

**Issue:** `_history` is a module-level list shared across all Gradio sessions and threads. Two concurrent `run_monitor` calls can interleave their `.append()` calls. In CPython, `list.append` is GIL-protected for the single call, but the pattern of read-then-write (e.g., `_history[-20:]` in `get_history_md`) is not atomic. More importantly, the list grows without bound — only `get_history_md` limits display to 20 entries, but the list itself accumulates indefinitely, leaking memory over a long-running deployment.

```python
import threading
_history_lock = threading.Lock()
_history: list[dict] = []
MAX_HISTORY = 100

# In run_monitor:
with _history_lock:
    _history.append({...})
    if len(_history) > MAX_HISTORY:
        del _history[:-MAX_HISTORY]
```

---

### [WARNING] Knowledge context always appends `...` even when content is not truncated

**File:** `src/utils/formatters.py:55`

**Issue:** The format string `f"> {knowledge_context[:500]}..."` unconditionally appends `...` regardless of whether the context was actually truncated. If `knowledge_context` is shorter than 500 characters, the report misleads the user into thinking content was cut.

```python
# Current:
lines.append(f"> {knowledge_context[:500]}...")

# Fix:
snippet = knowledge_context[:500]
suffix = "..." if len(knowledge_context) > 500 else ""
lines.append(f"> {snippet}{suffix}")
```

---

### [WARNING] `datetime.utcnow()` is deprecated and will be removed in Python 3.14

**File:** `src/nodes/alerter.py:21`

**Issue:** `datetime.utcnow()` has been deprecated since Python 3.12 and emits a `DeprecationWarning` in 3.12+ environments. While the project targets Python 3.10 for HF Spaces, this will silently break or warn when the runtime is upgraded. The fix is a one-liner.

```python
# Current:
from datetime import datetime
ts = datetime.utcnow().isoformat()

# Fix:
from datetime import datetime, timezone
ts = datetime.now(timezone.utc).isoformat()
```

---

### [WARNING] `error` field in `PipelineState` is defined but never written by any node

**File:** `src/graph/state.py:18`, `src/graph/monitor_graph.py:68`

**Issue:** `error: str` is declared in `PipelineState` and initialized to `""` in `monitor_pipeline`, but no node ever writes to it. If the intent was to capture node-level errors in state (for observability or routing), the implementation is incomplete. If it was abandoned, the field is dead code that misleads future maintainers.

**Fix:** Either implement error propagation (have nodes write `{"error": str(e)}` in their except blocks, and optionally use it as a routing condition), or remove the field from both `PipelineState` and the initial state dict.

---

### [WARNING] `records_processed` is in `INVERSE_METRICS` but has `None` thresholds — silent dead code

**File:** `src/config.py:26, 30`

**Issue:** `records_processed` is listed in `INVERSE_METRICS` (meaning "lower is worse"), but its threshold config is `{"warning": None, "critical": None}`. The threshold check in `_threshold_severity` short-circuits on `None`, so membership in `INVERSE_METRICS` has no effect. This is internally inconsistent: either the metric should have thresholds (making the inverse logic meaningful) or it should be removed from `INVERSE_METRICS` to avoid misleading future editors who add thresholds and expect inverse logic to apply.

**Fix:** Either add thresholds (e.g., `"warning": 10000, "critical": 1000`) or remove `records_processed` from `INVERSE_METRICS`.

---

### [INFO] `Any` imported but unused in `src/utils/metrics.py`

**File:** `src/utils/metrics.py:2`

**Issue:** `from typing import Optional, List, Dict, Any` — `Any` is not used anywhere in the file.

```python
# Fix:
from typing import Optional, List, Dict
```

---

### [INFO] `Any` imported but unused in `src/utils/formatters.py`

**File:** `src/utils/formatters.py:2`

**Issue:** `from typing import Any` is imported but not referenced anywhere in the file.

```python
# Fix: remove the import entirely
```

---

### [INFO] Deprecated `typing` generics — `List`, `Dict`, `Optional` should use built-in forms

**File:** `src/utils/metrics.py:2`, `src/nodes/detector.py:4`

**Issue:** Python 3.10+ (the project's target) supports native generic syntax: `list[float]`, `dict[str, list[float]]`, `float | None`. The `typing.List`, `typing.Dict`, `typing.Optional` forms are soft-deprecated since 3.9. Using the built-in forms is consistent with the rest of the codebase (other files use `list[str]`, `dict`, `str | None` directly).

```python
# metrics.py: replace
from typing import Optional, List, Dict
# with:
# (no import needed — use list[MetricPoint], dict[str, list[float]], str | None)

# detector.py: replace
from typing import Optional
def _zscore(value: float, history: list[float]) -> float | None:
```

---

### [INFO] `get_query_engine()` is marked deprecated but remains accessible as public API

**File:** `src/knowledge/runbook_index.py:63-67`

**Issue:** The method is documented as "Deprecated: use get_retriever()" but has no `@deprecated` decorator, no `warnings.warn()` call, and no leading underscore. Callers have no runtime signal that this method should not be used; the deprecation notice exists only in a docstring that most editors won't surface. Since the method triggers the MockLLM warning (as noted in project context), accidental usage has a real cost.

```python
import warnings

def get_query_engine(self):
    """Deprecated: use get_retriever() to avoid MockLLM."""
    warnings.warn(
        "get_query_engine() is deprecated and triggers MockLLM. Use get_retriever() instead.",
        DeprecationWarning,
        stacklevel=2,
    )
    if self._index is None:
        return None
    return self._index.as_query_engine(similarity_top_k=3)
```

---

### [INFO] `test_graph.py` does not mock the knowledge node — integration tests hit the filesystem

**File:** `tests/test_graph.py:21-34`

**Issue:** `test_full_graph_anomaly` invokes the full graph, which calls `knowledge_node`, which calls `get_runbook_index()`, which attempts to load from `INDEXES_DIR` and potentially calls `build_from_samples()` (reading from `RUNBOOKS_DIR`). This makes the test non-hermetic: its behavior depends on whether index files exist on disk from prior runs. The test passes only because `knowledge_node` catches all exceptions, but the test does not assert anything about the knowledge context. This is a hidden coupling between test runs.

**Fix:** Mock the knowledge layer in graph tests:
```python
from unittest.mock import patch

def test_full_graph_anomaly():
    from src.graph.monitor_graph import monitor_pipeline
    with patch("src.nodes.diagnoser.GROQ_API_KEY", ""), \
         patch("src.nodes.knowledge.get_runbook_index", side_effect=Exception("mocked")):
        result = monitor_pipeline({...})
    ...
```

---

_Reviewed: 2026-05-10_
_Reviewer: Claude (adversarial code review)_
_Depth: standard (with cross-file tracing)_
