"""Project 2, step 2: one question, three result lists side by side.

  python queries/03_hybrid_query.py "treaty of versailles"
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lab.common import client  # noqa: E402
from lab.search import dense_search, hybrid_search, keyword_search, show  # noqa: E402

q = sys.argv[1] if len(sys.argv) > 1 else "treaty of versailles"
c = client()
for name, fn in (("vector only", dense_search), ("keyword only (BM25)", keyword_search), ("hybrid (RRF)", hybrid_search)):
    print(f"\n{name}:")
    show(fn(c, q, limit=5))
