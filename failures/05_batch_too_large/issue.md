# Case 5: batch upsert too large or too fast

Run `python failures/05_batch_too_large/repro.py` (synthetic vectors).

## Customer issue (fictional)
> our backfill job dies partway through. sometimes a timeout, sometimes a 4xx, and we can't tell how much got written.

## First thing to check
Size of one request (points x dimension), client timeout, and `count` to see how much actually landed.

## What the run showed
--- attempt: one request with 20000 points

--- single upsert of 20000 points after 1.6s
exception type : qdrant_client.http.exceptions.UnexpectedResponse
http status    : 400
response body  : {"status":{"error":"JSON payload (151657857 bytes) is larger than allowed (limit: 33554432 bytes)"},"time":0.0}

points actually stored: 0 

--- fix: batches. total time by batch size (same 20k points, fresh collection each time)
 batch  seconds  points stored
   100      3.1          20000
   500      2.6          20000
  1000      2.5          20000
  2000      2.6          20000

## Root cause
One request carried more data than the server accepts (or took longer than the client waited).

## Fix
Batch (hundreds to low thousands of points), retry with backoff, make IDs stable so a retry can't duplicate (see case 7), verify with `count`.

## How to confirm
`count` equals the source row count; re-running the job leaves `count` unchanged.
