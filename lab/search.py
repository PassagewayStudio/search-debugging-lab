"""The four ways this lab searches. Used by queries/ and by the docs examples."""
from __future__ import annotations

from qdrant_client import models

from lab.common import COLLECTION, DENSE, SPARSE, embed_query


def dense_search(c, question, limit=10, flt=None, params=None, collection=COLLECTION):
    d, _ = embed_query(question)
    return c.query_points(
        collection, query=d, using=DENSE, query_filter=flt, search_params=params,
        limit=limit, with_payload=True,
    ).points


def keyword_search(c, question, limit=10, flt=None, collection=COLLECTION):
    """Ranked keyword search: BM25 sparse vector (not the text-index filter)."""
    _, s = embed_query(question)
    return c.query_points(
        collection, query=s, using=SPARSE, query_filter=flt, limit=limit, with_payload=True
    ).points


def hybrid_search(c, question, limit=10, flt=None, prefetch_limit=50, collection=COLLECTION):
    """Dense + BM25 fused with Reciprocal Rank Fusion, all in one Query API call."""
    d, s = embed_query(question)
    return c.query_points(
        collection,
        prefetch=[
            models.Prefetch(query=d, using=DENSE, limit=prefetch_limit, filter=flt),
            models.Prefetch(query=s, using=SPARSE, limit=prefetch_limit, filter=flt),
        ],
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        limit=limit,
        with_payload=True,
    ).points


def text_filter_search(c, phrase, limit=10, collection=COLLECTION):
    """Full-text *filter* (needs the text index). Unranked: it matches, it doesn't score."""
    pts, _ = c.scroll(
        collection,
        scroll_filter=models.Filter(
            must=[models.FieldCondition(key="text", match=models.MatchText(text=phrase))]
        ),
        limit=limit,
        with_payload=True,
    )
    return pts


def show(points, n=5):
    for i, p in enumerate(points[:n], 1):
        score = getattr(p, "score", None)
        s = f"{score:.4f}" if score is not None else "  --  "
        print(f"  {i}. [{s}] {p.payload.get('title')}")
