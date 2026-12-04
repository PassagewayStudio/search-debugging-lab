"""Project 2, step 1: add a full-text payload index and run a keyword (filter) query.

NOTE for readers: a text-index *filter* matches documents, it does not rank them.
Ranked keyword search in this lab is the BM25 sparse vector (see 03/04).

  python queries/02_fulltext_query.py "river delta"
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qdrant_client import models  # noqa: E402

from lab.common import COLLECTION, client  # noqa: E402
from lab.search import show, text_filter_search  # noqa: E402

phrase = sys.argv[1] if len(sys.argv) > 1 else "river delta"
c = client()

c.create_payload_index(
    COLLECTION,
    field_name="text",
    field_schema=models.TextIndexParams(
        type=models.TextIndexType.TEXT,
        tokenizer=models.TokenizerType.WORD,
        min_token_len=2,
        max_token_len=20,
        lowercase=True,
    ),
    wait=True,
)
print("text index on 'text' created (safe to re-run)")

hits = text_filter_search(c, phrase, limit=10)
cnt = c.count(
    COLLECTION,
    count_filter=models.Filter(must=[models.FieldCondition(key="text", match=models.MatchText(text=phrase))]),
    exact=True,
)
print(f"documents containing all tokens of {phrase!r}: {cnt.count}")
show(hits)
