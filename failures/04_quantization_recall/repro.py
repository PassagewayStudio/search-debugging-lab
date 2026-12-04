"""Case 4: recall drop after enabling quantization or lowering search effort.

Truth = exact (brute force) search on the same vectors. Recall@10 averaged over held-out queries.

Small collections may never build an HNSW index or use quantization under default optimizer
thresholds, which makes these knobs look like they do nothing. This script lowers the thresholds
so the index really gets built, and PRINTS indexed_vectors_count to prove it. Check the optimizer
docs for current threshold semantics before quoting results.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from qdrant_client import models  # noqa: E402

from lab.common import client, latency_stats, load_dense_vectors, recall_at_k, recreate, run_case, timed, wait_green  # noqa: E402

N_QUERIES = 100
OPT = models.OptimizersConfigDiff(indexing_threshold=1000)  # KB; default is much higher
HNSW = models.HnswConfigDiff(full_scan_threshold=10)  # KB; avoid brute-force fallback on small data

VARIANTS = {
    "none": None,
    "scalar_int8": models.ScalarQuantization(
        scalar=models.ScalarQuantizationConfig(type=models.ScalarType.INT8, quantile=0.99, always_ram=True)
    ),
    "binary": models.BinaryQuantization(binary=models.BinaryQuantizationConfig(always_ram=True)),
}


def main():
    c = client(timeout=120)
    rows = load_dense_vectors(c, 10000)
    if len(rows) < N_QUERIES + 500:
        raise SystemExit("load more data first: python data/load_data.py --reset --limit 5000")
    queries = [r[2] for r in rows[:N_QUERIES]]
    corpus = rows[N_QUERIES:]
    print(f"corpus={len(corpus)} vectors, queries={len(queries)} (held out)\n")

    for name, q in VARIANTS.items():
        cname = f"lab_fail_04_{name}"
        recreate(
            c, cname,
            vectors_config=models.VectorParams(size=len(corpus[0][2]), distance=models.Distance.COSINE),
            optimizers_config=OPT, hnsw_config=HNSW, quantization_config=q,
        )
        for i in range(0, len(corpus), 256):
            c.upsert(cname, points=[models.PointStruct(id=j, vector=v) for j, (_i, _t, v) in enumerate(corpus[i : i + 256], start=i)], wait=True)
        info = wait_green(c, cname)
        print(f"[{name}] points={info.points_count} indexed_vectors={info.indexed_vectors_count}")

    exact = models.SearchParams(exact=True)
    truth = {
        i: [p.id for p in c.query_points("lab_fail_04_none", query=q, limit=10, search_params=exact).points]
        for i, q in enumerate(queries)
    }

    settings = [
        ("none", "hnsw_ef=128", models.SearchParams(hnsw_ef=128)),
        ("none", "hnsw_ef=4", models.SearchParams(hnsw_ef=4)),
        ("scalar_int8", "default, rescore", models.SearchParams(quantization=models.QuantizationSearchParams(rescore=True))),
        ("scalar_int8", "no rescore", models.SearchParams(quantization=models.QuantizationSearchParams(rescore=False))),
        ("binary", "default, rescore", models.SearchParams(quantization=models.QuantizationSearchParams(rescore=True))),
        ("binary", "no rescore, hnsw_ef=4", models.SearchParams(hnsw_ef=4, quantization=models.QuantizationSearchParams(rescore=False))),
        ("binary", "rescore, oversampling=3", models.SearchParams(quantization=models.QuantizationSearchParams(rescore=True, oversampling=3.0))),
    ]
    print(f"\n{'collection':12s} {'search params':26s} {'recall@10':>9s} {'p50 ms':>8s} {'p95 ms':>8s}")
    for coll, label, params in settings:
        rec, lat = [], []
        for i, q in enumerate(queries):
            res, ms = timed(c.query_points, f"lab_fail_04_{coll}", query=q, limit=10, search_params=params)
            lat.append(ms)
            rec.append(recall_at_k(truth[i], [p.id for p in res.points]))
        s = latency_stats(lat)
        print(f"{coll:12s} {label:26s} {sum(rec) / len(rec):9.3f} {s['p50_ms']:8.2f} {s['p95_ms']:8.2f}")

    for name in VARIANTS:
        c.delete_collection(f"lab_fail_04_{name}")


if __name__ == "__main__":
    run_case(__file__, main)
