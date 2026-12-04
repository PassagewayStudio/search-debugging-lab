"""Project 2, steps 2-3: run each question as vector-only, keyword-only (BM25), and hybrid (RRF),
then write results/compare.md for YOU to judge. Edit queries/questions.json to taste.

The script does not pick winners. Read the top results, fill in the last two columns by hand,
and keep your reasoning honest: that is the part an interviewer will ask about.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lab.common import REPO_ROOT, client  # noqa: E402
from lab.search import dense_search, hybrid_search, keyword_search  # noqa: E402

c = client()
qs = json.loads((REPO_ROOT / "queries" / "questions.json").read_text())
out = ["# Vector vs keyword vs hybrid (top 3 titles each)\n"]
out.append("| Query | Vector only | Keyword only (BM25) | Hybrid (RRF) | Best top result | Why (one sentence) |")
out.append("|---|---|---|---|---|---|")
for q in qs:
    cols = []
    for fn in (dense_search, keyword_search, hybrid_search):
        titles = [p.payload["title"] for p in fn(c, q["text"], limit=3)]
        cols.append("<br>".join(f"{i}. {t}" for i, t in enumerate(titles, 1)) or "(no results)")
    out.append(f"| {q['text']} _({q['kind']})_ | {cols[0]} | {cols[1]} | {cols[2]} | TODO | TODO |")

path = REPO_ROOT / "results" / "compare.md"
path.write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
print(f"\n[saved to {path.relative_to(REPO_ROOT)}; fill in the TODO columns by hand]")
