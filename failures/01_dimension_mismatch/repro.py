"""Case 1: vector size doesn't match the collection (upsert and query)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from qdrant_client import models  # noqa: E402

from lab.common import client, recreate, run_case, show_error  # noqa: E402

NAME = "lab_fail_01"


def main():
    c = client()
    recreate(c, NAME, vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE))
    print("collection created: size=384, cosine\n")

    try:
        c.upsert(NAME, points=[models.PointStruct(id=1, vector=[0.1] * 768)])
    except Exception as e:  # noqa: BLE001
        show_error("upsert a 768-d vector into a 384-d collection", e)

    try:
        c.query_points(NAME, query=[0.1] * 768, limit=3)
    except Exception as e:  # noqa: BLE001
        show_error("query with a 768-d vector against a 384-d collection", e)

    # Variant: named vectors. Collection has "dense", client sends the default unnamed vector.
    recreate(c, NAME, vectors_config={"dense": models.VectorParams(size=384, distance=models.Distance.COSINE)})
    try:
        c.upsert(NAME, points=[models.PointStruct(id=1, vector=[0.1] * 384)])
    except Exception as e:  # noqa: BLE001
        show_error("upsert an unnamed vector into a collection that only has a named vector 'dense'", e)

    # Diagnose + confirm: what does the collection actually expect?
    info = c.get_collection(NAME)
    print("--- diagnose: collection config says")
    print(info.config.params.vectors)

    # Fix
    c.upsert(NAME, points=[models.PointStruct(id=1, vector={"dense": [0.1] * 384})])
    print("\n--- fix: upsert with the right name and size")
    print("points_count =", c.count(NAME).count)
    c.delete_collection(NAME)


if __name__ == "__main__":
    run_case(__file__, main)
