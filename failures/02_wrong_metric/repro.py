"""Case 2: wrong distance metric. Results look plausible but are ranked differently.

Two experiments on the loaded 'articles' vectors:
  A) the real vectors (bge output is normalized): does the metric even matter?
  B) the same vectors with random per-document scale (what you get from a model that
     does NOT normalize): now Dot and Euclid disagree with Cosine.
Metric: overlap of top-10 ids vs the Cosine collection of the same vectors.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from qdrant_client import models  # noqa: E402

from lab.common import client, load_dense_vectors, recall_at_k, recreate, run_case  # noqa: E402

N_DOCS = 2000
N_QUERIES = 50
METRICS = {"cosine": models.Distance.COSINE, "dot": models.Distance.DOT, "euclid": models.Distance.EUCLID}


def build(c, name, dist, rows, scale):
    recreate(c, name, vectors_config=models.VectorParams(size=len(rows[0][2]), distance=dist))
    pts = [
        models.PointStruct(id=i, vector=[x * scale[i] for x in vec], payload={"title": title})
        for i, (_id, title, vec) in enumerate(rows)
    ]
    for i in range(0, len(pts), 256):
        c.upsert(name, points=pts[i : i + 256], wait=True)


def experiment(c, rows, scale, label):
    for m, d in METRICS.items():
        build(c, f"lab_fail_02_{m}", d, rows, scale)
    queries = [rows[i][2] for i in range(N_QUERIES)]  # unscaled query vectors
    truth = []
    for q in queries:
        truth.append([p.id for p in c.query_points("lab_fail_02_cosine", query=q, limit=10).points])
    print(f"=== {label}: top-10 overlap with cosine (1.00 = identical ranking)")
    for m in ("dot", "euclid"):
        overlaps = []
        for q, t in zip(queries, truth):
            got = [p.id for p in c.query_points(f"lab_fail_02_{m}", query=q, limit=10).points]
            overlaps.append(recall_at_k(t, got))
        print(f"  {m:7s}: mean overlap {sum(overlaps) / len(overlaps):.2f}")
    # one concrete example a customer would paste
    q = queries[0]
    print(f"\n  example query = vector of doc '{rows[0][1]}'")
    for m in ("cosine", "dot"):
        titles = [p.payload["title"] for p in c.query_points(f"lab_fail_02_{m}", query=q, limit=5).points]
        print(f"  {m:7s} top5: {titles}")
    print()


def main():
    c = client()
    rows = load_dense_vectors(c, N_DOCS)
    if len(rows) < N_QUERIES:
        raise SystemExit("load the dataset first: python data/load_data.py --reset")
    print(f"{len(rows)} real document vectors, {N_QUERIES} queries\n")
    experiment(c, rows, [1.0] * len(rows), "A: normalized vectors (as stored)")
    rnd = random.Random(7)
    scale = [rnd.uniform(0.2, 5.0) for _ in rows]
    experiment(c, rows, scale, "B: same vectors, random per-doc norm 0.2-5.0 (unnormalized model)")
    for m in METRICS:
        c.delete_collection(f"lab_fail_02_{m}")


if __name__ == "__main__":
    run_case(__file__, main)
