"""Case 7: re-upserting the same IDs (overwrite) vs new IDs (duplicates), and how to confirm.

Tiny synthetic collection so the output is readable.
"""
import sys
import uuid
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from qdrant_client import models  # noqa: E402

from lab.common import client, recreate, run_case  # noqa: E402

NAME = "lab_fail_07"
V = [0.1, 0.2, 0.3, 0.4]


def doc(id_, url, version):
    return models.PointStruct(id=id_, vector=V, payload={"url": url, "version": version, "title": f"Doc {url[-1]}"})


def main():
    c = client()
    recreate(c, NAME, vectors_config=models.VectorParams(size=4, distance=models.Distance.COSINE))
    urls = [f"https://example.test/doc/{i}" for i in range(3)]

    c.upsert(NAME, points=[doc(i, u, 1) for i, u in enumerate(urls)], wait=True)
    print("after first load       : count =", c.count(NAME).count)

    c.upsert(NAME, points=[doc(i, u, 2) for i, u in enumerate(urls)], wait=True)
    print("re-upsert SAME ids     : count =", c.count(NAME).count, "| versions:", [p.payload["version"] for p in c.retrieve(NAME, ids=[0, 1, 2])])

    # Customer pipeline generates a fresh random id on every run:
    c.upsert(NAME, points=[doc(str(uuid.uuid4()), u, 3) for u in urls], wait=True)
    print("re-upsert NEW random ids: count =", c.count(NAME).count)
    hits = c.query_points(NAME, query=V, limit=10).points
    print("top-10 titles          :", [p.payload["title"] for p in hits], "(duplicates!)\n")

    print("--- diagnose: group stored points by url")
    pts, _ = c.scroll(NAME, limit=100, with_payload=["url", "version"])
    for url, n in Counter(p.payload["url"] for p in pts).items():
        print(f"  {url}: {n} points, versions {sorted(p.payload['version'] for p in pts if p.payload['url'] == url)}")

    print("\n--- fix: deterministic id from the natural key, then delete the strays")
    strays = [p.id for p in pts]  # every old point: random-uuid duplicates AND the original integer ids
    c.delete(NAME, points_selector=models.PointIdsList(points=strays), wait=True)
    stable = lambda u: str(uuid.uuid5(uuid.NAMESPACE_URL, u))  # noqa: E731
    for run in (1, 2):
        c.upsert(NAME, points=[doc(stable(u), u, 10 + run) for u in urls], wait=True)
    pts, _ = c.scroll(NAME, limit=100, with_payload=["url", "version"])
    print("after fix, 2 more runs : count =", c.count(NAME, exact=True).count, "(one point per url, stable across runs)")
    print("  versions stored:", sorted(p.payload["version"] for p in pts))

    print("\n--- partial update note: set_payload merges, upsert replaces the whole point")
    c.set_payload(NAME, payload={"note": "added"}, points=[stable(urls[0])], wait=True)
    print("set_payload keeps other fields:", c.retrieve(NAME, ids=[stable(urls[0])])[0].payload)
    c.upsert(NAME, points=[models.PointStruct(id=stable(urls[0]), vector=V, payload={"url": urls[0]})], wait=True)
    print("upsert without 'version'/'note' drops them:", c.retrieve(NAME, ids=[stable(urls[0])])[0].payload)
    c.delete_collection(NAME)


if __name__ == "__main__":
    run_case(__file__, main)
