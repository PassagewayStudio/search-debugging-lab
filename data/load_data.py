"""Load Simple English Wikipedia intros into Qdrant (dense + BM25 sparse).

Dataset : wikimedia/wikipedia, config 20231101.simple  (Hugging Face)
License : Wikipedia text is CC BY-SA 4.0 (also GFDL). CONFIRM on the dataset card
          before publishing and keep the attribution line in the README.
No API keys. Embeddings run locally with fastembed.

Usage (from repo root):
  python data/load_data.py --reset            # download ~5000 intros, embed, upsert
  python data/load_data.py --reset --limit 300  # tiny run for CI / quick tests
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qdrant_client import models  # noqa: E402

from lab.common import (  # noqa: E402
    COLLECTION, DENSE, DENSE_DIM, SPARSE, client, embed_docs, wait_green,
)

CACHE = Path(__file__).with_name("articles.jsonl")  # gitignored
SOURCE = "simple.wikipedia.org (wikimedia/wikipedia 20231101.simple, CC BY-SA 4.0)"


def bucket(words: int) -> str:
    return "short" if words < 60 else "medium" if words < 100 else "long"


def fetch(limit: int) -> list[dict]:
    from datasets import load_dataset

    ds = load_dataset("wikimedia/wikipedia", "20231101.simple", split="train", streaming=True)
    rows = []
    for r in ds:
        intro = r["text"].split("\n\n")[0].strip()
        words = intro.split()
        if len(words) < 40:  # skip stubs
            continue
        text = " ".join(words[:120])
        rows.append({"title": r["title"], "url": r["url"], "text": text, "words": len(text.split())})
        if len(rows) >= limit:
            break
    return rows


def read_rows(limit: int, refresh: bool) -> list[dict]:
    if CACHE.exists() and not refresh:
        rows = [json.loads(line) for line in CACHE.read_text(encoding="utf-8").splitlines()]
        if len(rows) >= limit:
            return rows[:limit]
    rows = fetch(limit)
    CACHE.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=5000)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--reset", action="store_true", help="drop and recreate the collection")
    ap.add_argument("--refresh", action="store_true", help="re-download instead of using the cache")
    a = ap.parse_args()

    c = client(timeout=120)
    if a.reset and c.collection_exists(COLLECTION):
        c.delete_collection(COLLECTION)
    if not c.collection_exists(COLLECTION):
        c.create_collection(
            COLLECTION,
            vectors_config={DENSE: models.VectorParams(size=DENSE_DIM, distance=models.Distance.COSINE)},
            sparse_vectors_config={SPARSE: models.SparseVectorParams(modifier=models.Modifier.IDF)},
        )
        print(f"created collection '{COLLECTION}' (dense {DENSE_DIM}d cosine + bm25 sparse/IDF)")

    rows = read_rows(a.limit, a.refresh)
    print(f"{len(rows)} documents; embedding + upserting in batches of {a.batch}")
    t0 = time.perf_counter()
    for i in range(0, len(rows), a.batch):
        chunk = rows[i : i + a.batch]
        dense, sparse = embed_docs([r["text"] for r in chunk])
        points = [
            models.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, r["url"])),  # stable ID: re-runs overwrite, never duplicate
                vector={DENSE: d, SPARSE: s},
                payload={
                    "title": r["title"], "url": r["url"], "text": r["text"],
                    "words": r["words"], "bucket": bucket(r["words"]), "source": SOURCE,
                },
            )
            for r, d, s in zip(chunk, dense, sparse)
        ]
        c.upsert(COLLECTION, points=points, wait=True)
        print(f"  upserted {min(i + a.batch, len(rows))}/{len(rows)}", end="\r")
    print(f"\ndone in {time.perf_counter() - t0:.1f}s")
    info = wait_green(c, COLLECTION)
    print(f"points_count={info.points_count} status={info.status}")


if __name__ == "__main__":
    main()
