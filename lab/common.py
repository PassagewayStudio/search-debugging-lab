"""Shared helpers for the search debugging lab.

Everything here talks to a LOCAL Qdrant (docker compose up). No secrets needed.
"""
from __future__ import annotations

import os
import platform
import statistics
import sys
import time
import traceback
from importlib.metadata import version as _pkg_version
from datetime import datetime, timezone
from pathlib import Path

import httpx
from qdrant_client import QdrantClient, models

URL = os.environ.get("QDRANT_URL", "http://localhost:6333")
API_KEY = os.environ.get("QDRANT_API_KEY") or None  # unset for the local lab
COLLECTION = os.environ.get("LAB_COLLECTION", "articles")

DENSE = "dense"  # named dense vector
SPARSE = "bm25"  # named sparse vector
DENSE_MODEL = "BAAI/bge-small-en-v1.5"  # 384 dims, normalized output
SPARSE_MODEL = "Qdrant/bm25"
DENSE_DIM = 384

REPO_ROOT = Path(__file__).resolve().parents[1]


def client(timeout: int = 30) -> QdrantClient:
    return QdrantClient(url=URL, api_key=API_KEY, timeout=timeout)


# ---------------------------------------------------------------- embeddings
_dense = None
_sparse = None


def _dense_model():
    global _dense
    if _dense is None:
        from fastembed import TextEmbedding

        _dense = TextEmbedding(DENSE_MODEL)
    return _dense


def _sparse_model():
    global _sparse
    if _sparse is None:
        from fastembed import SparseTextEmbedding

        _sparse = SparseTextEmbedding(SPARSE_MODEL)
    return _sparse


def embed_docs(texts: list[str]):
    """Return (dense_vectors, sparse_vectors) for documents."""
    dense = [v.tolist() for v in _dense_model().passage_embed(texts)]
    sparse = [
        models.SparseVector(indices=e.indices.tolist(), values=e.values.tolist())
        for e in _sparse_model().embed(texts)
    ]
    return dense, sparse


def embed_query(text: str):
    """Return (dense_vector, sparse_vector) for one query string."""
    dense = next(iter(_dense_model().query_embed(text))).tolist()
    e = next(iter(_sparse_model().query_embed(text)))
    sparse = models.SparseVector(indices=e.indices.tolist(), values=e.values.tolist())
    return dense, sparse


# ------------------------------------------------------------------- timing
def timed(fn, *args, **kwargs):
    """Run fn, return (result, milliseconds)."""
    t0 = time.perf_counter()
    out = fn(*args, **kwargs)
    return out, (time.perf_counter() - t0) * 1000


def latency_stats(samples_ms: list[float]) -> dict:
    s = sorted(samples_ms)
    p95 = s[min(len(s) - 1, int(round(0.95 * (len(s) - 1))))]
    return {"n": len(s), "p50_ms": round(statistics.median(s), 2), "p95_ms": round(p95, 2)}


def recall_at_k(truth_ids: list, got_ids: list) -> float:
    if not truth_ids:
        return 1.0
    return len(set(truth_ids) & set(got_ids)) / len(truth_ids)


# --------------------------------------------------------------- collections
def recreate(c: QdrantClient, name: str, **create_kwargs) -> None:
    if c.collection_exists(name):
        c.delete_collection(name)
    c.create_collection(name, **create_kwargs)


def wait_green(c: QdrantClient, name: str, timeout: float = 600) -> models.CollectionInfo:
    """Block until the collection finished optimizing (status green)."""
    t0 = time.time()
    while True:
        info = c.get_collection(name)
        if info.status == models.CollectionStatus.GREEN:
            return info
        if time.time() - t0 > timeout:
            raise TimeoutError(f"{name} not green after {timeout}s (status={info.status})")
        time.sleep(1)


# ------------------------------------------------------------------ capture
class _Tee:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for st in self.streams:
            st.write(s)
        return len(s)

    def flush(self):
        for st in self.streams:
            st.flush()


def server_version() -> str:
    try:
        return httpx.get(URL, timeout=5).json().get("version", "unknown")
    except Exception as e:  # noqa: BLE001
        return f"unreachable ({e.__class__.__name__})"


def header() -> None:
    print(f"# captured: {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    print(f"# qdrant server: {server_version()}  |  qdrant-client: {_pkg_version('qdrant-client')}")
    print(f"# python: {platform.python_version()}  |  {platform.platform()}")
    print()


def run_case(script_file: str, main) -> None:
    """Run main() and tee everything printed into captured_output.txt next to the script."""
    out = Path(script_file).resolve().parent / "captured_output.txt"
    with open(out, "w", encoding="utf-8") as f:
        real = sys.stdout
        sys.stdout = _Tee(real, f)
        try:
            header()
            main()
        except Exception:  # noqa: BLE001
            traceback.print_exc(file=sys.stdout)
            raise
        finally:
            sys.stdout = real
    print(f"\n[saved to {out.relative_to(REPO_ROOT)}]")


def show_error(label: str, exc: BaseException, max_chars: int = 700) -> None:
    """Print what a customer would actually see for a failed call."""
    print(f"--- {label}")
    print(f"exception type : {type(exc).__module__}.{type(exc).__name__}")
    status = getattr(exc, "status_code", None)
    if status is not None:
        print(f"http status    : {status}")
    body = getattr(exc, "content", None)
    if body:
        body = body.decode("utf-8", "replace") if isinstance(body, bytes) else str(body)
        print(f"response body  : {body[:max_chars]}")
    else:
        print(f"message        : {str(exc)[:max_chars]}")
    print()


def load_dense_vectors(c: QdrantClient, limit: int, collection: str = COLLECTION):
    """Pull (id, title, dense_vector) from the loaded collection."""
    pts, _ = c.scroll(collection, limit=limit, with_vectors=[DENSE], with_payload=["title"])
    return [(p.id, p.payload.get("title"), p.vector[DENSE]) for p in pts]
