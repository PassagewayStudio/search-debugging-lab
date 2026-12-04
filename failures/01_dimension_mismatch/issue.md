# Case 1: dimension mismatch

Run `python failures/01_dimension_mismatch/repro.py`, then fill in the blanks from `captured_output.txt`.

## Customer issue (fictional, written in the style of a Slack message)
> hey, we switched our embedding model last night and now every upsert fails. nothing else changed on our side. is the cluster down?

## First thing to check
Is it the cluster or the request? Hit `GET /collections/<name>` and compare `config.params.vectors.size` to `len(vector)` in the failing request.

## What the response showed (paste from captured_output.txt)
- Upsert error: HTTP 400, Wrong input: Vector dimension error: expected dim: 384, got 768
- Query error: Same message, also got HTTP 400
- Named-vector variant error: HTTP 400, Wrong input: Not existing vector name error:

## Root cause
The collection was created for the old model's dimension. The new model emits a different size. The server is fine; it is refusing vectors it can't compare.

## Fix
Create a new collection with the new size, re-embed and reload (vector size can't be changed in place), switch traffic, delete the old one. Pin the model name and dimension in one config so they can't drift apart.

## How to confirm
`GET /collections/<name>` shows the new size; `count` matches the source; a known query returns a sensible top result.
