# search-debugging-lab

A hands-on lab for **vector and full-text search debugging on Qdrant**. I load a public dataset, run vector, keyword and hybrid queries, then break things on purpose and write up each failure the way a customer would report it and the way I'd diagnose it.

> **Lab only.** Local Docker, public data, no secrets. This is Qdrant practice. It is not experience with any other search product.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

docker compose up -d                 # Qdrant on 127.0.0.1:6333 only
curl -s localhost:6333 | head -c 200 # note the version in the table below

python data/load_data.py --reset     # first run downloads the dataset + embedding models
python queries/01_vector_query.py "why is the sky blue"
```

Reset everything: `docker compose down && rm -rf qdrant_storage && docker compose up -d`, then reload. Re-running `load_data.py` without `--reset` is safe (stable IDs overwrite, they don't duplicate).

| | |
|---|---|
| Qdrant server version | 1.20.3 |
| qdrant-client | 1.20.0 |
| Dense model | `BAAI/bge-small-en-v1.5` (384-d, cosine) |
| Sparse model | `Qdrant/bm25` |
| Machine | macOS-27.2.1-arm64 |

## Dataset and license
Simple English Wikipedia article intros (`wikimedia/wikipedia`, config `20231101.simple`, first ~5000 articles with 40+ word intros), truncated to 120 words. The dataset card lists the text as licensed under CC BY-SA 3.0 and the GFDL; see the [dataset card](https://huggingface.co/datasets/wikimedia/wikipedia) for the attribution terms. Payload fields: `title`, `url`, `text`, `words`, `bucket` (short/medium/long by word count), `source`. (The original plan listed category and date; this dataset has neither, so `bucket` and `words` stand in as filterable fields.)

## Projects

| # | What | Run | Status |
|---|---|---|---|
| 1 | Load data, vector query + latency | `queries/01_vector_query.py` | Completed |
| 2 | Full-text index, hybrid, 3-way comparison | `queries/02..04` | Completed |
| 3 | Seven failures | `failures/*/repro.py` | Completed |
| 4 | Docs examples, Slack replies, product note | `docs/` | Completed |
| 5 | CI: secret scan, lint, tests | `.github/workflows/ci.yml` | CI added |

### Vector vs keyword vs hybrid (top 3 titles each)

In all five queries the three methods return the **same #1 result**. The differences are in positions 2 and 3, so the "best" column judges the top three.

| Query | Vector only | Keyword only (BM25) | Hybrid (RRF) | Best top 3 | Why (one sentence) |
|---|---|---|---|---|---|
| why is the sky blue _(natural-language question)_ | 1. Sky<br>2. Blue<br>3. Rainbow | 1. Sky<br>2. Rainbow<br>3. Uranos | 1. Sky<br>2. Rainbow<br>3. Blue | Vector or hybrid | Same #1; BM25 drifts to Uranos at #3. |
| largest desert on earth _(short factual)_ | 1. Atacama Desert<br>2. Great Barrier Reef<br>3. United Arab Emirates | 1. Atacama Desert<br>2. Western Sahara<br>3. Rajasthan | 1. Atacama Desert<br>2. Western Sahara<br>3. Rajasthan | BM25 or hybrid | The data has no Sahara or Antarctic Desert article (a text search for "Sahara" finds only Mali, Western Sahara and Arabic language), so no method can give the right answer. BM25 and hybrid stay on deserts; vector drifts to unrelated pages. |
| photosynthesis _(single exact keyword)_ | 1. Photosynthesis<br>2. Chlorophyll<br>3. Carbon dioxide | 1. Photosynthesis<br>2. Leaf<br>3. Chalk | 1. Photosynthesis<br>2. Chlorophyll<br>3. Leaf | Hybrid | Tie on #1; BM25 adds Chalk at #3, hybrid avoids it. |
| how do airplanes stay in the air _(paraphrase: words differ from the article)_ | 1. Helicopter<br>2. Airport<br>3. Fixed-wing aircraft | 1. Helicopter<br>2. Air space<br>3. Wright brothers | 1. Helicopter<br>2. Air space<br>3. Fixed-wing aircraft | None clearly | All three put Helicopter first. Only vector and hybrid include Fixed-wing aircraft, the closest on-topic article. The data may lack an article that explains lift. |
| Treaty of Versailles _(named entity)_ | 1. Treaty of Versailles<br>2. Allies of World War II<br>3. Nazi Germany | 1. Treaty of Versailles<br>2. Hague Convention<br>3. Geneva Conventions | 1. Treaty of Versailles<br>2. Hague Convention<br>3. Allies of World War II | Vector | Same #1; vector's follow-ups are historically related, while BM25's are just other treaties. |

### Failures

Each `failures/NN_*/` has `issue.md` (customer message, diagnosis, fix, confirmation) and `repro.py` (run it; it writes `captured_output.txt` with server and client versions).

| Case | Symptom | Cause | Measured |
|---|---|---|---|
| 1 dimension mismatch | upserts/queries rejected | vector size ≠ collection size | HTTP 400: `Wrong input: Vector dimension error: expected dim: 384, got 768` |
| 2 wrong metric | none on real data; ranking diverges only for unnormalized vectors | metric vs normalization | top-10 overlap with cosine: 1.00 on real vectors; 0.20 (dot) and 0.18 (euclid) on randomly scaled vectors |
| 3 unindexed filter | filtered queries slow | no payload index | p50 14.49 → 2.73 ms, p95 16.02 → 3.49 ms (before → after index); recall unchanged |
| 4 quantization | relevance drops | precision loss, no rescore, low ef | recall@10 for binary quantization: 0.856 (rescore only), 0.969 (rescore + oversampling=3), 0.559 (no rescore, hnsw_ef=4) |
| 5 batch too large | rejected request | request size over the server limit | one 20,000-point request: HTTP 400, 151,657,857 bytes vs a 33,554,432-byte limit, 0 points stored; batches of 500 to 2000 loaded all 20,000 in about 2.5 s |
| 6 missing collection / field | 404, or silent empty results | wrong name / typo'd key | 404 for a missing collection; a typo'd filter field returned 0 results with no error (real field: 2,336) |
| 7 duplicates / stale | count grows, repeats in results | random IDs per run | count 3 → 6 with random IDs; back to 3 with stable IDs (details below) |

Synthetic random vectors are used in cases 3, 5 and 7 and labelled as such in the scripts. Cases 4 and 6 use the real loaded data. Case 2 uses the real vectors, plus a second run where each vector is randomly rescaled to imitate an unnormalized model.

#### Case 2: why overlap was 1.00
On the real embeddings, cosine, dot and euclid return identical top-10 lists. `bge-small` outputs normalized vectors, so all three metrics rank the same, and a "wrong" metric is harmless in this case. When I scaled each vector by a random factor between 0.2 and 5.0, overlap with cosine fell to 0.20 for dot and 0.18 for euclid, and the dot results became unrelated (for example Brush and Teaspoon for a "Fishing hook" query). That second experiment is constructed, so it shows a worst case, not a real model. **Takeaway:** check whether your embedding model normalizes before picking a metric.

#### Case 3: before and after
| | p50 | p95 | recall@10 vs exact |
|---|---|---|---|
| Before index | 14.49 ms | 16.02 ms | 1.00 |
| After index | 2.73 ms | 3.49 ms | 1.00 |

100,000 synthetic 384-d vectors; the filter matches 100 points (0.1%); 100 queries on one laptop in Docker.

#### Case 4: recall measured against exact search
Recall@10 over 100 held-out queries on 4,900 real vectors. Two runs agreed to about ±0.01, so only larger gaps count. Latency differences (about 2.5 to 3.6 ms) were within noise at this size.

| Collection | Search params | recall@10 |
|---|---|---|
| none | hnsw_ef=128 | 1.000 |
| none | hnsw_ef=4 | 0.964 |
| scalar int8 | rescore | 1.000 |
| scalar int8 | no rescore | 0.953 |
| binary | rescore | 0.856 |
| binary | rescore, oversampling=3 | 0.969 |
| binary | no rescore, hnsw_ef=4 | 0.559 |

#### Case 7: duplicates and stale data
| Step | Count | What it shows |
|---|---|---|
| First load | 3 | baseline |
| Re-upsert the same IDs | 3 | overwritten; every payload at version 2 |
| Re-upsert with new random IDs | 6 | duplicates; the top 10 returned each title twice, and each URL had versions 2 and 3 |
| Fix: stable IDs from the URL (uuid5), delete the old points, run twice | 3 | one point per URL, all at the latest version |

`upsert` replaces the whole point, while `set_payload` merges: an upsert that omitted `version` dropped it.

## Lessons
- **Check the data before blaming the search.** The "largest desert" query failed because the dataset has no Sahara article. A text search for the term confirmed it.
- **Silent failures cost more than loud ones.** A typo in a filter field returned zero results and no error, while an unindexed `order_by` told me exactly what to create.
- **Measure before recommending.** Quantization looked fine on latency and cost up to 44% recall (binary, no rescore, low ef) until I compared against exact search.
- **Make re-runs safe.** Stable IDs from a natural key turn "run it again" from a duplicate bug into a no-op.

## Docs
- [`docs/examples.md`](docs/examples.md): three copy-paste examples, run by `scripts/run_examples.py`
- [`docs/slack-replies.md`](docs/slack-replies.md): customer-channel replies
- [`docs/product-feedback.md`](docs/product-feedback.md): confusing messages, for product

## CI
GitHub Actions runs a gitleaks secret scan, ruff, pytest smoke tests against a Qdrant service container, and docs example 3.

## Safety
`.env` is gitignored and not needed locally. Qdrant is bound to `127.0.0.1`. Nothing here is exposed to the internet.
