# Case 6: missing collection, and an unknown field in a filter

Run `python failures/06_missing_collection_and_field/repro.py` (needs the loaded dataset).

## Customer issues (fictional, two messages)
> 1. we deployed to staging and every query returns 404.
> 2. our category filter returns zero results for everything since yesterday's release, but unfiltered search is fine.

## First thing to check
1. List collections; compare the name in the request byte for byte.
2. Pull one real point and compare its payload keys with the key in the filter.

## What the run showed
- Missing collection: 404, Not found: Collection `articlez` doesn't exist!
- Filter on typo'd field: no error, 0 results. The real field bucket matches 2,336 documents, and the typo buckett matches 0.
- Unknown vector name: 400, Not existing vector name error: densee.
- `order_by` on an unindexed field: 400, "No range index for order_by key: words. Please create one to use order_by.

## Root cause
Write what happened. The product-feedback angle: if a typo'd field silently returns nothing, a customer can't tell "no matches" from "wrong field". Say whether that is what you observed.

## Fix
Fix the name or key. Optionally create a payload index so the field is listed in `payload_schema` and easy to check.

## How to confirm
`count` with the filter is non-zero; the field appears in a sampled payload.
