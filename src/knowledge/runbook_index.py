from __future__ import annotations
import logging
import threading
from pathlib import Path
from src.config import EMBED_MODEL, INDEXES_DIR, RUNBOOKS_DIR

logger = logging.getLogger(__name__)
_runbook_index_instance = None
_runbook_index_lock = threading.Lock()

SUPPORTED = {".txt", ".md", ".pdf"}


def _build_embed_model():
    from llama_index.embeddings.huggingface import HuggingFaceEmbedding
    return HuggingFaceEmbedding(model_name=EMBED_MODEL)


class RunbookIndex:
    def __init__(self) -> None:
        self._embed_model = _build_embed_model()
        self._index = None
        self._doc_count = 0
        if self._persisted_exists():
            self.load()

    def add_texts(self, texts: list[str], metadata: list[dict] | None = None) -> int:
        from llama_index.core import Document, VectorStoreIndex
        from llama_index.core.settings import Settings
        Settings.embed_model = self._embed_model
        Settings.llm = None

        meta = metadata or [{} for _ in texts]
        docs = [Document(text=t, metadata=m) for t, m in zip(texts, meta) if t.strip()]
        if not docs:
            return 0
        if self._index is None:
            self._index = VectorStoreIndex.from_documents(docs, embed_model=self._embed_model, show_progress=False)
        else:
            for d in docs:
                self._index.insert(d)
        self._doc_count += len(docs)
        self.save()
        return len(docs)

    def build_from_samples(self) -> int:
        # CR-2: guard against missing directory on fresh deploy / HF Spaces cold start
        if not RUNBOOKS_DIR.exists():
            logger.info("[RunbookIndex] Runbooks directory not found: %s", RUNBOOKS_DIR)
            return 0
        files = [p for p in RUNBOOKS_DIR.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED]
        if not files:
            logger.info("[RunbookIndex] No runbook files found in %s", RUNBOOKS_DIR)
            return 0
        texts = []
        for f in files:
            try:
                texts.append(f.read_text(encoding="utf-8"))
            except Exception as e:
                logger.warning("[RunbookIndex] Could not read %s: %s", f, e)
        return self.add_texts(texts, [{"source": str(f)} for f in files])

    def get_retriever(self, top_k: int = 3):
        """Return a retriever (no LLM needed — avoids MockLLM issue)."""
        if self._index is None:
            return None
        return self._index.as_retriever(similarity_top_k=top_k)

    def get_query_engine(self):
        """Deprecated: use get_retriever() to avoid MockLLM."""
        if self._index is None:
            return None
        return self._index.as_query_engine(similarity_top_k=3)

    def save(self):
        if self._index is None:
            return
        INDEXES_DIR.mkdir(parents=True, exist_ok=True)
        self._index.storage_context.persist(persist_dir=str(INDEXES_DIR))

    def load(self):
        try:
            from llama_index.core import StorageContext, load_index_from_storage
            from llama_index.core.settings import Settings
            Settings.embed_model = self._embed_model
            Settings.llm = None
            sc = StorageContext.from_defaults(persist_dir=str(INDEXES_DIR))
            self._index = load_index_from_storage(sc)
            logger.info("[RunbookIndex] Loaded from %s", INDEXES_DIR)
        except Exception as e:
            logger.warning("[RunbookIndex] Load failed: %s", e)
            self._index = None

    def is_empty(self) -> bool:
        return self._index is None

    @property
    def doc_count(self) -> int:
        return self._doc_count

    def _persisted_exists(self) -> bool:
        return (INDEXES_DIR / "docstore.json").exists()


def get_runbook_index() -> RunbookIndex:
    """Return the singleton RunbookIndex, building it if needed. Thread-safe."""
    global _runbook_index_instance
    if _runbook_index_instance is None:
        with _runbook_index_lock:
            # Double-checked locking: re-check inside the lock
            if _runbook_index_instance is None:
                instance = RunbookIndex()
                if instance.is_empty():
                    instance.build_from_samples()
                _runbook_index_instance = instance
    return _runbook_index_instance
