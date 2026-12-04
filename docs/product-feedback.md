# What I'd tell Product and Engineering

Observations from running seven failure cases against a local Qdrant. Tested on **Qdrant 1.20.3**, **qdrant-client 1.20.0**, REST API. Every message below is copied from `failures/*/captured_output.txt`.

Most of the error messages I hit were clear. Two things cost me real diagnosis time, and one is a small suggestion.

## What was already good (keep doing this)
- **`order_by` without an index** (case 6): names the field, says to create an index, and links the docs page. I'd use this as the template for the others.
- **Dimension mismatch** (case 1): `expected dim: 384, got 768` gives both numbers, so the fix is obvious.
- **Missing collection** (case 6): 404 with the collection name in the message.
- **Oversized request** (case 5): reports the request size and the limit in bytes.

## 1. A filter on a field that doesn't exist returns nothing, with no signal
- **What I did:** queried with a filter on `buckett` (a typo for `bucket`).
- **What I saw:** HTTP 200 and an empty result list. `count` with the typo'd field was 0; with the real field it was 2,336.
- **What would help:** nothing may be needed in the API itself, since payloads are schemaless and an unknown key legitimately matches no points. But a customer can't tell "no matches" from "wrong field name." A docs note on this exact symptom, or an optional warning when a filter key appears in no point or index, would save a support round trip.
- **Who it hurts:** anyone who renames a payload field or ships a typo. The symptom is "zero results since the last release" with no error anywhere to follow.

## 2. The vector-name error doesn't list valid names, and is blank for the default vector
- **What I did:** (a) upserted an unnamed vector into a collection that only has a named vector `dense`; (b) queried with the name `densee`.
- **What I saw:**
  - (a) HTTP 400: `Wrong input: Not existing vector name error: ` (nothing after the colon, because the name sent was the empty default)
  - (b) HTTP 400: `Wrong input: Not existing vector name error: densee`
- **What would help:** list the valid names for the collection (`available vector names: dense, bm25`), and say "the default (unnamed) vector" when the name is empty. The error then points straight at the fix.
- **Who it hurts:** someone moving from a single unnamed vector to named or sparse vectors, who gets a message ending in a blank.

## 3. Small suggestion: say how to raise the request size limit
- **What I saw:** `JSON payload (151657857 bytes) is larger than allowed (limit: 33554432 bytes)`, HTTP 400.
- **Suggestion:** if the limit is configurable, a short pointer to the setting in the message would help. The message already gives the numbers; this is a nit.

## Before filing anything upstream
These are my observations on one version. Before opening an issue:
- [ ] Re-test on the latest Qdrant release.
- [ ] Search existing issues and the docs for each item.
- [ ] Check whether the docs already cover the silent-filter behavior.
- [ ] Confirm the request-size limit is configurable and find the setting's name (item 3).

If one holds up, file it with the exact request and response from the captured output. Only describe it as "contributed" after it's submitted.
