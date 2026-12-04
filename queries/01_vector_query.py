"""Project 1: run a vector query and print results + latency.

  python queries/01_vector_query.py "why is the sky blue"
  python queries/01_vector_query.py "volcano eruption" --bucket short
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qdrant_client import models  # noqa: E402

from lab.common import client, embed_query, latency_stats, timed, DENSE, COLLECTION  # noqa: E402
from lab.search import show  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("question")
ap.add_argument("--limit", type=int, default=5)
ap.add_argument("--bucket", choices=["short", "medium", "long"], help="optional payload filter")
a = ap.parse_args()

c = client()
flt = None
if a.bucket:
    flt = models.Filter(must=[models.FieldCondition(key="bucket", match=models.MatchValue(value=a.bucket))])

dense, _ = embed_query(a.question)
run = lambda: c.query_points(COLLECTION, query=dense, using=DENSE, query_filter=flt, limit=a.limit, with_payload=True)  # noqa: E731
run()  # warm-up, not counted
samples = [timed(run)[1] for _ in range(20)]
res = run().points

print(f"query: {a.question!r}  filter: bucket={a.bucket}")
show(res, a.limit)
print(f"server round trip (query vector already computed): {latency_stats(samples)}")
