# Case 2: wrong distance metric

Run `python failures/02_wrong_metric/repro.py` (needs the loaded dataset).

## Customer issue (fictional)
> search works but the results feel off. the top hit is often a long, generic article and the one we expect is at #6. no errors anywhere.

## First thing to check
Which metric is the collection using, and which metric was the embedding model trained for? Does the model output normalized vectors?

## What the run showed (paste numbers)
- A, normalized vectors: dot overlap mean overlap 1.00, euclid overlap mean overlap 1.00
- B, unnormalized vectors: dot overlap mean overlap 0.20, euclid overlap mean overlap 0.18
- Example top-5 under cosine vs dot: 
  cosine  top5: ['Fishing hook', 'Fishing rod', 'Carp', 'Fin', 'Arrow']
  dot     top5: ['Brush', 'Capillary', 'Teaspoon', 'Research', 'Golf']

## Root cause
Write what the numbers say. Expected shape to verify, not assume: with normalized vectors the metrics agree on ranking; once vector length varies, dot product rewards large vectors and euclid mixes length into distance, so ranking changes without any error.

## Fix
Use the metric the model documents (cosine for most text models). Recreate the collection; distance can't be switched on an existing one (confirm in the current docs).

## How to confirm
Re-run the overlap check against a cosine reference, plus the customer's "expected at #6" query.
