# Case 3: slow filtered query, no payload index

Run `python failures/03_unindexed_filter/repro.py` (synthetic 100k random vectors; use `--n` for more).

## Customer issue (fictional)
> unfiltered queries are ~Xms but as soon as we add `tenant_id = 42` it gets way slower, and sometimes we get fewer relevant results back. same data, same box.

## First thing to check
`GET /collections/<name>`: is `tenant_id` listed in `payload_schema`? Does the filter match a small fraction of the data?

## What the run showed (paste numbers)
| | p50 ms | p95 ms | recall@10 vs exact |
|---|---|---|---|
| before index | 14.49 | 16.02 | 1.00 |
| after index | 2.73 | 3.49 | 1.00 |

## Root cause
No index on the filtered field. Fill in what the numbers support, and say plainly if the gap was small at this size.

## Fix
`create_payload_index` on the field with the right schema type (integer here), wait for green.

## How to confirm
Same 100 queries before and after; `payload_schema` lists the field; recall vs exact search.
