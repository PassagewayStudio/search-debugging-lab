# Case 4: recall drop after quantization / lower search effort

Run `python failures/04_quantization_recall/repro.py` (needs the loaded dataset).

## Customer issue (fictional)
> we turned on quantization to cut memory and latency improved, but our relevance eval dropped. results are "close but not quite right".

## First thing to check
What are the quantization type, rescore setting and `hnsw_ef`? Compare against an exact search (`exact=True`) on the same data, not against intuition.

## What the run showed (paste the table)
corpus=4900 vectors, queries=100 (held out)

[none] points=4900 indexed_vectors=4900
[scalar_int8] points=4900 indexed_vectors=4608
[binary] points=4900 indexed_vectors=4864

collection   search params              recall@10   p50 ms   p95 ms
none         hnsw_ef=128                    1.000     3.59     4.34
none         hnsw_ef=4                      0.974     2.93     3.99
scalar_int8  default, rescore               1.000     2.47     3.24
scalar_int8  no rescore                     0.961     2.84     3.63
binary       default, rescore               0.843     2.80     3.50
binary       no rescore, hnsw_ef=4          0.571     2.55     3.32

## Root cause / tradeoff
Quantization compresses vectors and speeds up comparison at the cost of precision; rescoring with original vectors recovers most of it at some latency cost. Write the actual measured tradeoff for this dataset. Binary quantization is generally recommended for higher-dimensional vectors (check docs); this lab uses 384-d, so say whether that showed.

## Fix
Enable rescoring / oversampling, raise `hnsw_ef`, or use scalar instead of binary. Pick based on the customer's recall target, not mine.

## How to confirm
Re-run recall@10 vs exact on a held-out query set the customer trusts.
