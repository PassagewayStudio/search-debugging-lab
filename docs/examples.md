# Docs-style examples

Three copy-paste examples. Each one is self-contained and runs against the local lab (`docker compose up -d`, then `python data/load_data.py --reset`). `scripts/run_examples.py` extracts and runs every `python` block below, so they can't quietly rot.

Expected output blocks come from real runs of these exact snippets.

## 1. Vector query with a filter

Find the three most similar short articles to a question. The filter field should have a payload index at scale (see failure case 3); at lab size it works without one.

```python
from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models

client = QdrantClient(url="http://localhost:6333")
model = TextEmbedding("BAAI/bge-small-en-v1.5")

query_vector = next(iter(model.query_embed("why is the sky blue"))).tolist()

hits = client.query_points(
    "articles",
    query=query_vector,
    using="dense",
    query_filter=models.Filter(
        must=[models.FieldCondition(key="bucket", match=models.MatchValue(value="short"))]
    ),
    limit=3,
    with_payload=["title", "bucket"],
).points

for h in hits:
    print(round(h.score, 3), h.payload["title"], h.payload["bucket"])
```

Expected output:

```
0.694 Blue short
0.69 Rainbow short
0.64 Red short
```

The filter matters here: an unfiltered query for the same question puts "Sky" first, but "Sky" isn't a short article, so it's excluded.

## 2. Hybrid query (vector + keyword, fused)

Run a dense query and a BM25 query, then merge the two ranked lists with Reciprocal Rank Fusion in one request.

```python
from fastembed import SparseTextEmbedding, TextEmbedding
from qdrant_client import QdrantClient, models

client = QdrantClient(url="http://localhost:6333")
dense_model = TextEmbedding("BAAI/bge-small-en-v1.5")
sparse_model = SparseTextEmbedding("Qdrant/bm25")

question = "Treaty of Versailles"
dense = next(iter(dense_model.query_embed(question))).tolist()
s = next(iter(sparse_model.query_embed(question)))
sparse = models.SparseVector(indices=s.indices.tolist(), values=s.values.tolist())

hits = client.query_points(
    "articles",
    prefetch=[
        models.Prefetch(query=dense, using="dense", limit=50),
        models.Prefetch(query=sparse, using="bm25", limit=50),
    ],
    query=models.FusionQuery(fusion=models.Fusion.RRF),
    limit=3,
    with_payload=["title"],
).points

for h in hits:
    print(round(h.score, 3), h.payload["title"])
```

Expected output:

```
1.0 Treaty of Versailles
0.533 Hague Convention
0.333 Allies of World War II
```

RRF scores come from rank positions, not similarity, so don't compare them to the dense scores in example 1.

## 3. Safe batch upsert

Upsert in batches with stable IDs and a retry, then verify the count. Re-running it doesn't create duplicates. Uses a scratch collection and made-up vectors, so it needs no model.

```python
import time
import uuid

from qdrant_client import QdrantClient, models

client = QdrantClient(url="http://localhost:6333", timeout=30)
name = "docs_example_batch"
docs = [{"url": f"https://example.test/doc/{i}", "title": f"Doc {i}"} for i in range(2500)]

if client.collection_exists(name):
    client.delete_collection(name)
client.create_collection(name, vectors_config=models.VectorParams(size=4, distance=models.Distance.COSINE))


def to_point(d):
    n = int(d["title"].split()[1])
    vec = [1.0, n % 7, n % 11, n % 13]  # stand-in for a real embedding
    # Stable ID from the natural key: a retry or a re-run overwrites instead of duplicating.
    return models.PointStruct(id=str(uuid.uuid5(uuid.NAMESPACE_URL, d["url"])), vector=vec, payload=d)


def upsert_batch(batch, tries=4):
    for attempt in range(tries):
        try:
            client.upsert(name, points=batch, wait=True)
            return
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(2**attempt)


for _ in range(2):  # run twice on purpose
    for i in range(0, len(docs), 500):
        upsert_batch([to_point(d) for d in docs[i : i + 500]])
    print("points stored:", client.count(name, exact=True).count)

client.delete_collection(name)
```

Expected output:

```
points stored: 2500
points stored: 2500
```

The count is the same after the second run because each ID is derived from the document's URL, so re-running overwrites instead of adding copies.

---
Tested on Qdrant 1.20.3 and qdrant-client 1.20.0. Scores may differ in the last digit across machines and versions; the titles and their order should match.
