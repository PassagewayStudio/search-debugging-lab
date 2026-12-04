# search-debugging-lab

A hands-on lab for **vector and full-text search debugging on Qdrant**. I load a public dataset, run vector, keyword and hybrid queries, then break things on purpose and write up each failure the way a customer would report it and the way I'd diagnose it.

> **Lab only.** Local Docker, public data, no secrets. This is Qdrant practice. It is not experience with any other search product.

> **Status: scaffold.** The code and write-ups are in place, but results are blank until I run them. Every `TODO` below and in `failures/*/issue.md` gets filled from real captured output. Delete this note when none are left.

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
| qdrant-client / fastembed | 1.20.1 / `TODO` |
| Dense model | `BAAI/bge-small-en-v1.5` (384-d, cosine) |
| Sparse model | `Qdrant/bm25` |
| Machine | maOS-27.2.1-arm64 |

## Dataset and license
Simple English Wikipedia article intros (`wikimedia/wikipedia`, config `20231101.simple`, first ~5000 articles with 40+ word intros), truncated to 120 words. Wikipedia text is CC BY-SA 4.0; **confirm on the dataset card and keep this attribution**. Payload fields: `title`, `url`, `text`, `words`, `bucket` (short/medium/long by word count), `source`. (The original plan listed category and date; this dataset has neither, so `bucket` and `words` stand in as filterable fields.)

## Projects

| # | What | Run | Status |
|---|---|---|---|
| 1 | Load data, vector query + latency | `queries/01_vector_query.py` | Completed |
| 2 | Full-text index, hybrid, 3-way comparison | `queries/02..04` | Completed |
| 3 | Seven failures | `failures/*/repro.py` | Completed |
| 4 | Docs examples, Slack replies, product note | `docs/` | Completed |
| 5 | CI, post, optional upstream issue | `.github/`, | TODO |

### Vector vs keyword vs hybrid (top 3 titles each)

| Query | Vector only | Keyword only (BM25) | Hybrid (RRF) | Best top result | Why (one sentence) |
|---|---|---|---|---|---|
| why is the sky blue _(natural-language question)_ | 1. Sky<br>2. Blue<br>3. Rainbow | 1. Sky<br>2. Rainbow<br>3. Uranos | 1. Sky<br>2. Rainbow<br>3. Blue | Vector only | vector or hybrid, BM25 drifts to Uranos |
| largest desert on earth _(short factual)_ | 1. Atacama Desert<br>2. Great Barrier Reef<br>3. United Arab Emirates | 1. Atacama Desert<br>2. Western Sahara<br>3. Rajasthan | 1. Atacama Desert<br>2. Western Sahara<br>3. Rajasthan | BM25 or RRF | Both kept results on deserts, vector drifted off topic  |
| photosynthesis _(single exact keyword)_ | 1. Photosynthesis<br>2. Chlorophyll<br>3. Carbon dioxide | 1. Photosynthesis<br>2. Leaf<br>3. Chalk | 1. Photosynthesis<br>2. Chlorophyll<br>3. Leaf | RRF | tie on #1, BM25 adds chalk, hybrid avoids it|
| how do airplanes stay in the air _(paraphrase (words differ from the article))_ | 1. Helicopter<br>2. Airport<br>3. Fixed-wing aircraft | 1. Helicopter<br>2. Air space<br>3. Wright brothers | 1. Helicopter<br>2. Air space<br>3. Fixed-wing aircraft | Bm25 | no method got a good #1, suggests dataset may lack a lift or airplane article |
| Treaty of Versailles _(named entity)_ | 1. Treaty of Versailles<br>2. Allies of World War II<br>3. Nazi Germany | 1. Treaty of Versailles<br>2. Hague Convention<br>3. Geneva Conventions | 1. Treaty of Versailles<br>2. Hague Convention<br>3. Allies of World War II | Vector | same #1, vectors follow-ups are historically related |


### Failures

Each `failures/NN_*/` has `issue.md` (customer message, diagnosis, fix, confirmation), `repro.py` (run it; it writes `captured_output.txt` with server and client versions), and nothing else you need.

| Case | Symptom | Cause | Measured |
|---|---|---|---|
| 1 dimension mismatch | upserts/queries rejected | vector size ≠ collection size | error text: Wrong input: Vector dimension error: expected dim: 384, got 768 |
| 2 wrong metric | no error, ranking looks off | metric vs normalization | top-10 overlap: with cosine (1.00 = identical ranking) |
| 3 unindexed filter | filtered queries slow | no payload index | p50/p95 before/after: 14.49 2.73 , 16.02 3.49 |
| 4 quantization | relevance drops | precision loss, no rescore, low ef | recall@10 vs exact: rescore only	0.856, rescore + oversampling=3	0.969, no rescore, hnsw_ef=4	0.559 |
| 5 batch too large | timeouts / rejected request | request size | error + batch table: {"status":{"error":"JSON payload (151657857 bytes) is larger than allowed (limit: 33554432 bytes)"},"time":0.0} |
| 6 missing collection / field | 404, or silent empty results | wrong name / typo'd key | what was loud vs silent: Errors reported vs. The filter on buckett returns an empty list with no error |
| 7 duplicates / stale | count grows, repeats in results | random IDs per run | counts: 3 |

Synthetic random vectors are used in cases 3, 5 and 7 and labelled as such in the scripts. Cases 2, 4 and 6 use the real loaded data.

## Docs
- [`docs/examples.md`](docs/examples.md): three copy-paste examples, run by `scripts/run_examples.py`
- [`docs/slack-replies.md`](docs/slack-replies.md): customer-channel replies
- [`docs/product-feedback.md`](docs/product-feedback.md): confusing messages, for product
- [`docs/resume-checklist.md`](docs/resume-checklist.md): what you can claim and when (keep this one private; remove before publishing if you like)

## CI
GitHub Actions: gitleaks secret scan, ruff, pytest smoke tests against a Qdrant service container, and docs example 3.

## Safety
`.env` is gitignored and not needed locally. Qdrant is bound to `127.0.0.1`. Nothing here is exposed to the internet.
