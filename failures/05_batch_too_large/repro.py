"""Case 5: one giant upsert request vs safe batching.

SYNTHETIC random vectors (labelled). The giant request is built to exceed the server's default
request size limit; the exact error text is whatever your server version returns. It is
captured, not assumed. Memory note: ~20k x 384 floats as Python lists uses a few hundred MB.
"""
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from qdrant_client import models  # noqa: E402

from lab.common import client, recreate, run_case, show_error  # noqa: E402

NAME = "lab_fail_05"
DIM, N = 384, 20_000


def points(rng, n, start=0):
    vecs = rng.standard_normal((n, DIM), dtype=np.float32)
    return [models.PointStruct(id=start + i, vector=vecs[i].tolist(), payload={"i": start + i}) for i in range(n)]


def upsert_with_retry(c, batch, tries=4):
    for attempt in range(tries):
        try:
            return c.upsert(NAME, points=batch, wait=True)
        except Exception:  # noqa: BLE001
            if attempt == tries - 1:
                raise
            time.sleep(2 ** attempt)  # 1s, 2s, 4s


def main():
    rng = np.random.default_rng(1)
    c = client(timeout=10)
    recreate(c, NAME, vectors_config=models.VectorParams(size=DIM, distance=models.Distance.COSINE))

    print(f"--- attempt: one request with {N} points\n")
    t0 = time.perf_counter()
    try:
        c.upsert(NAME, points=points(rng, N), wait=True)
        print("it worked on this setup, raise N to hit the limit")
    except Exception as e:  # noqa: BLE001
        show_error(f"single upsert of {N} points after {time.perf_counter() - t0:.1f}s", e)
    print("points actually stored:", c.count(NAME).count, "\n")

    print("--- fix: batches. total time by batch size (same 20k points, fresh collection each time)")
    print(f"{'batch':>6s} {'seconds':>8s} {'points stored':>14s}")
    data = points(rng, N)
    for size in (100, 500, 1000, 2000):
        recreate(c, NAME, vectors_config=models.VectorParams(size=DIM, distance=models.Distance.COSINE))
        t0 = time.perf_counter()
        for i in range(0, N, size):
            upsert_with_retry(c, data[i : i + size])
        print(f"{size:6d} {time.perf_counter() - t0:8.1f} {c.count(NAME).count:14d}")
    c.delete_collection(NAME)


if __name__ == "__main__":
    run_case(__file__, main)
