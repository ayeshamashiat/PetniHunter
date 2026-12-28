"""Does petnihunter/guard_fast.py decide exactly like petnihunter/guard.py, and how much faster is it?

  python scripts/compare_fast.py --limit 300 --workers 4      # equivalence on a seeded test subset
  python scripts/compare_fast.py --timing 60                  # sequential, caches cleared: seconds and web requests per item

Both versions are run on each question back to back (the order alternates), against the live sites.
Because Wikipedia is live, a difference is re-run once; a difference that stays is a real one.
Questions that need the language-model extractor are skipped (no paid calls here).
Writes results/guard_fast_compare.md.
"""
import argparse
import json
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from petnihunter import guard as G, guard_fast as F   # noqa: E402

KEYS = ("action", "title", "qid", "fact", "text", "via", "score")


def view(res):
    return {k: res.get(k) for k in KEYS}


def both(q, fast_first):
    pair = [("fast", F.answer), ("old", G.answer)]
    out = {}
    for name, fn in (pair if fast_first else pair[::-1]):
        out[name] = view(fn(q))
    return out


def load_rows(limit, seed):
    rows = [json.loads(l) for l in open(ROOT / "data/dataset.jsonl", encoding="utf-8")]
    rows = [r for r in rows if r["split"] == "test"]
    if limit:
        rows = random.Random(seed).sample(rows, limit)
    keep = [r for r in rows if G.extract(r["question"])]
    return keep, len(rows) - len(keep)


def equivalence(rows, workers):
    def one(ir):
        i, r = ir
        res = both(r["question"], i % 2 == 0)
        if res["fast"] != res["old"]:                    # live sites can change between the two calls: ask again once
            res = both(r["question"], i % 2 == 1)
        return r, res

    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(one, enumerate(rows)))


def timing(rows):
    t = {"old": [0.0, 0], "fast": [0.0, 0]}
    for r in rows:
        for name, fn in (("old", G.answer), ("fast", F.answer)):
            G._CACHE.clear(); F.clear_caches()           # no help from earlier questions
            before = F.REQUESTS[0] if name == "fast" else None
            if name == "old":
                n = [0]; orig = G.S.get
                def counting(*a, **k):
                    n[0] += 1; return orig(*a, **k)
                G.S.get = counting
            t0 = time.perf_counter()
            fn(r["question"])
            t[name][0] += time.perf_counter() - t0
            if name == "old":
                G.S.get = orig; t[name][1] += n[0]
            else:
                t[name][1] += F.REQUESTS[0] - before
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="seeded test subset for the equivalence check (0 = whole test split)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timing", type=int, default=0, help="also time this many items one by one")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    rows, skipped = load_rows(a.limit, a.seed)
    print(f"equivalence on {len(rows)} template questions ({skipped} skipped: need the LLM extractor)", flush=True)
    t0 = time.perf_counter()
    res = equivalence(rows, a.workers)
    diffs = [(r, x) for r, x in res if x["fast"] != x["old"]]
    errs = sum(1 for r, x in res if "action" in x["old"] and "error" in (x["old"]["action"], x["fast"]["action"]))
    print(f"done in {time.perf_counter() - t0:.0f}s: identical {len(res) - len(diffs)}/{len(res)}; differ {len(diffs)}; with an error row {errs}")
    for r, x in diffs[:15]:
        print(f"  id {r['id']} {r['question']}\n    old : {x['old']}\n    fast: {x['fast']}")

    lines = [f"# guard_fast vs guard (run {time.strftime('%Y-%m-%d')})", "",
             f"- items compared: {len(res)} test questions that match a template ({skipped} skipped, they need the LLM extractor)",
             f"- identical decisions and text: {len(res) - len(diffs)}/{len(res)}",
             f"- differences after one re-run: {len(diffs)} (rows with a network error: {errs})"]
    if diffs:
        lines += ["", "## differences", ""] + [f"- id {r['id']}: old `{x['old']['action']}` {x['old']['title']} / fast `{x['fast']['action']}` {x['fast']['title']}" for r, x in diffs]
    if a.timing:
        sub = random.Random(a.seed + 1).sample(rows, min(a.timing, len(rows)))
        t = timing(sub)
        n = len(sub)
        lines += ["", f"## speed, {n} items one at a time, nothing cached between questions", "",
                  "| version | seconds per item | web requests per item |", "|---|---|---|",
                  f"| guard.py | {t['old'][0] / n:.2f} | {t['old'][1] / n:.1f} |",
                  f"| guard_fast.py | {t['fast'][0] / n:.2f} | {t['fast'][1] / n:.1f} |",
                  "", "Timing depends on the network and the time of day; run both on the same day."]
        print("\n".join(lines[-6:]))
    (ROOT / "results/guard_fast_compare.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
