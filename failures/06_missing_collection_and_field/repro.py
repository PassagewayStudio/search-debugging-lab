"""Case 6: wrong collection name, and a filter on a field that doesn't exist (typo).

The interesting finding is usually that one of these is a loud error and the other is silent.
Needs the loaded 'articles' collection.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from qdrant_client import models  # noqa: E402

from lab.common import COLLECTION, DENSE, client, embed_query, run_case, show_error  # noqa: E402


def flt(key, value):
    return models.Filter(must=[models.FieldCondition(key=key, match=models.MatchValue(value=value))])


def main():
    c = client()
    d, _ = embed_query("river delta")

    try:
        c.query_points("articlez", query=d, using=DENSE, limit=3)  # typo in collection name
    except Exception as e:  # noqa: BLE001
        show_error("query a collection that does not exist ('articlez')", e)

    for key in ("bucket", "buckett"):  # real field vs typo'd field
        res = c.query_points(COLLECTION, query=d, using=DENSE, query_filter=flt(key, "short"), limit=3).points
        print(f"--- filter {key}='short' -> {len(res)} results (no exception raised)")
        print("   ", [p.payload["title"] for p in res], "\n")

    n_typo = c.count(COLLECTION, count_filter=flt("buckett", "short"), exact=True).count
    n_real = c.count(COLLECTION, count_filter=flt("bucket", "short"), exact=True).count
    print(f"count with real field: {n_real}; count with typo'd field: {n_typo}\n")

    try:
        c.query_points(COLLECTION, query=d, using="densee", limit=3)  # typo in vector name
    except Exception as e:  # noqa: BLE001
        show_error("query with a vector name that does not exist ('densee')", e)

    try:  # order_by needs an index on the field
        c.scroll(COLLECTION, order_by=models.OrderBy(key="words"), limit=3)
    except Exception as e:  # noqa: BLE001
        show_error("order_by a payload field that has no index ('words')", e)

    print("--- diagnose: what fields does Qdrant think exist?")
    print("indexed payload fields:", list(c.get_collection(COLLECTION).payload_schema))
    sample = c.scroll(COLLECTION, limit=1, with_payload=True)[0][0].payload
    print("fields in a real point:", sorted(sample))


if __name__ == "__main__":
    run_case(__file__, main)
