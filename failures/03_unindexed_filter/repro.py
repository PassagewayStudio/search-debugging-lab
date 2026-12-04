"""Case 3: filtered query on a payload field with no index; add the index; measure.

Uses SYNTHETIC random vectors (labelled as such) so the collection is big enough for the
difference to show. 5k real docs is too small to feel it.

  python failures/03_unindexed_filter/repro.py            # 100k points
  python failures/03_unindexed_filter/repro.py --n 300000
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from qdrant_client import models  # noqa: E402

from lab.common import client, latency_stats, recall_at_k, recreate, run_case, timed, wait_green  # noqa: E402

NAME = "lab_fail_03"
DIM = 384
TENANTS = 1000  # each tenant owns ~0.1% of the data: a selective filter


def main(n: int):
    c = client(timeout=120)
    rng = np.random.default_rng(42)
    recreate(c, NAME, vectors_config=models.VectorParams(size=DIM, distance=models.Distance.COSINE))
    print(f"synthetic data: {n} random {DIM}-d vectors, payload tenant_id in 0..{TENANTS - 1}\n")
    for start in range(0, n, 1000):
        m = min(1000, n - start)
        vecs = rng.standard_normal((m, DIM), dtype=np.float32)
        c.upsert(
            NAME,
            points=[
                models.PointStruct(id=start + i, vector=vecs[i].tolist(), payload={"tenant_id": int((start + i) % TENANTS)})
                for i in range(m)
            ],
            wait=True,
        )
    info = wait_green(c, NAME)
    print(f"points={info.points_count} indexed_vectors={info.indexed_vectors_count} payload_schema={info.payload_schema}\n")

    flt = models.Filter(must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value=42))])
    queries = rng.standard_normal((100, DIM), dtype=np.float32).tolist()

    def measure(label):
        lat, recalls = [], []
        for q in queries:
            res, ms = timed(c.query_points, NAME, query=q, query_filter=flt, limit=10)
            lat.append(ms)
        for q in queries[:20]:
            got = [p.id for p in c.query_points(NAME, query=q, query_filter=flt, limit=10).points]
            truth = [p.id for p in c.query_points(NAME, query=q, query_filter=flt, limit=10,
                                                  search_params=models.SearchParams(exact=True)).points]
            recalls.append(recall_at_k(truth, got))
        print(f"{label}: {latency_stats(lat)}  recall@10 vs exact (20 queries): {sum(recalls) / len(recalls):.2f}")
        return lat

    print("filter matches", c.count(NAME, count_filter=flt, exact=True).count, "points")
    measure("BEFORE index")
    c.create_payload_index(NAME, field_name="tenant_id", field_schema=models.PayloadSchemaType.INTEGER, wait=True)
    wait_green(c, NAME)
    print("\ncreated payload index on tenant_id (integer)\n")
    measure("AFTER index ")
    print("\npayload_schema now:", c.get_collection(NAME).payload_schema)
    c.delete_collection(NAME)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100_000)
    args = ap.parse_args()
    run_case(__file__, lambda: main(args.n))
