"""Extract every ```python block from docs/examples.md and run it. Fails loudly if any breaks.

  python scripts/run_examples.py            # all three (examples 1-2 need the loaded dataset + model)
  python scripts/run_examples.py --only 3   # just example 3 (no model needed)
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

md = (Path(__file__).resolve().parents[1] / "docs" / "examples.md").read_text(encoding="utf-8")
blocks = re.findall(r"```python\n(.*?)```", md, flags=re.S)

ap = argparse.ArgumentParser()
ap.add_argument("--only", type=int)
a = ap.parse_args()

failed = 0
for i, code in enumerate(blocks, 1):
    if a.only and i != a.only:
        continue
    print(f"\n===== example {i} =====")
    with tempfile.TemporaryDirectory() as d:  # run from an empty dir, not the repo
        f = Path(d) / f"example_{i}.py"
        f.write_text(code, encoding="utf-8")
        r = subprocess.run([sys.executable, "-I", str(f)], cwd=d)
    failed += r.returncode != 0
sys.exit(1 if failed else 0)
