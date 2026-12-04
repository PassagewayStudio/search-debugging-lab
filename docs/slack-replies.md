# Slack-style replies (drafts)

Three replies to customer messages from the failure cases (messages are fictional, from `failures/*/issue.md`). Tone: short, direct, one snippet, one next step.

---

## Case 1: "every upsert fails after we switched embedding models"

> Cluster's fine, it's rejecting the vectors. Your collection is set up for 384 dims and the new model outputs 768. Error you're seeing is Wrong input: Vector dimension error: expected dim: 384, got 768.
>
> Quick check:
> ```python
> client.get_collection("your_collection").config.params.vectors
> ```
> Vector size can't be changed in place. Easiest path: create a new collection at the new size, re-embed + load into it, flip your app over, then delete the old one. Want me to sketch the loader so it can be re-run safely?

## Case 3: "filtered queries got way slower"

> I'd bet on the filter field not being indexed. In my repro (100,000 points) a filter on `tenant_id` went from p50 14.49 ms to 2.73 ms after adding an index.
>
> Check `payload_schema` on your collection. If `tenant_id` isn't listed:
> ```python
> client.create_payload_index("your_collection", "tenant_id", models.PayloadSchemaType.INTEGER)
> ```
> Run your slow query before and after and tell me the p50s. If it doesn't move, send me the filter and the collection size and I'll dig further.

## Case 4: "quantization hurt our relevance"

> Scalar went from 0.953 to 1.000 with rescore, and binary went from 0.856 to 0.969 with rescore plus oversampling (n=4,900 docs, 384-d, recall vs exact search). Latency was about equal at this size.
>
> Try rescoring first:
> ```python
> search_params=models.SearchParams(quantization=models.QuantizationSearchParams(rescore=True))
> ```
> If you need to tell whether a change helped, measure recall against `exact=True` on queries you trust. What recall are you aiming for? That decides whether we keep quantization, switch type, or turn it off.
