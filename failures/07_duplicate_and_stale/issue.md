# Case 7: duplicates and stale data

Run `python failures/07_duplicate_and_stale/repro.py` (tiny synthetic collection).

## Customer issue (fictional)
> after our nightly sync, search returns the same article 3 times, and one of them has old text. `count` keeps growing even though the source hasn't.

## First thing to check
Does the pipeline generate a new ID each run? Group stored points by the natural key (url) and look for more than one point per key.

## What the run showed
- Same IDs re-upserted: count stayed 3 and all payloads became version 2, so it overwrote.
- New random IDs: count went to 6, and top-10 returned each title twice.
- Per-url group-by: 2 points per URL, versions 2 and 3. This is the customer's "one of them has old text."
- set_payload vs upsert behavior: set_payload kept the other fields and added note, while upsert replaced the whole point and dropped version and note.

## Root cause
Upsert with an existing ID replaces that point. A new ID is a new point. Random IDs per run therefore duplicate everything.

## Fix
Derive the ID from the natural key (uuid5 of the URL), delete the strays, re-run twice and confirm `count` doesn't move.

## How to confirm
`count` stable across runs; scroll grouped by url shows one point each; the newest `version` is the one stored.
