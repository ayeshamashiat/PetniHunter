"""Guard ablations: the REAL guard (petnihunter/guard.py) with one component changed at a time.

Free to run (no Tinker). Every Wikipedia/Wikidata response is cached on disk (data/cache/wiki.sqlite), so all
variants read the SAME frozen snapshot of the web (fair comparison) and re-runs take minutes, not 20+ minutes.
The first run of the default variant fills the cache; its date is the snapshot date.

  python scripts/guard_ablate.py --run-all            # every variant on the test split + table results/ablations.md
  python scripts/guard_ablate.py --run default raw_sim
  python scripts/guard_ablate.py --table              # rebuild the table from saved files
  python scripts/evaluate.py --guard scripts.guard_ablate:v_raw_sim --name abl_raw_sim     # one variant by hand

DISCIPLINE: these are descriptive ablations run on the test split. Nothing in petnihunter/guard.py is changed
because of them. A setting could only be adopted after being chosen on TRAIN (see data/SPLIT.md).
"""
import argparse
import json
import sqlite3
import subprocess
import sys
import threading
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import petnihunter.guard as G  # noqa: E402

# ------------------------------------------------------------------ disk cache for all web calls
DB = ROOT / "data" / "cache" / "wiki.sqlite"
DB.parent.mkdir(parents=True, exist_ok=True)
_conn = sqlite3.connect(DB, check_same_thread=False)
_conn.execute("PRAGMA journal_mode=WAL")
_conn.execute("PRAGMA synchronous=OFF")
_conn.execute("CREATE TABLE IF NOT EXISTS c (k TEXT PRIMARY KEY, v BLOB)")
_lock = threading.Lock()
_orig_get = G._get


def _cached_get(url, params):
    key = json.dumps([url, sorted((k, str(v)) for k, v in params.items())], ensure_ascii=False)
    with _lock:
        row = _conn.execute("SELECT v FROM c WHERE k=?", (key,)).fetchone()
    if row:
        return json.loads(zlib.decompress(row[0]))
    d = _orig_get(url, params)             # raises LookupError_ on a network failure: failures are never cached
    with _lock:
        _conn.execute("INSERT OR REPLACE INTO c VALUES (?,?)", (key, zlib.compress(json.dumps(d, ensure_ascii=False).encode())))
        _conn.commit()
    return d


G._get = _cached_get

# ------------------------------------------------------------------ the variants (each changes ONE thing)
_ORIG = {"fold": G.fold, "wp_search": G.wp_search, "is_type": G.is_type, "sim": G.sim, "EXACT": G.EXACT, "NEAR": G.NEAR}


def _lev_sim(a, b):
    """1 - normalised Levenshtein distance, on the folded names."""
    a, b = _ORIG["fold"](a), _ORIG["fold"](b)
    if not a and not b:
        return 1.0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return 1 - prev[-1] / max(len(a), len(b))


def _tri_sim(a, b):
    """Jaccard similarity of character trigrams, on the folded names."""
    def grams(s):
        s = f"  {_ORIG['fold'](s)} "
        return {s[i:i + 3] for i in range(len(s) - 2)}
    x, y = grams(a), grams(b)
    return len(x & y) / len(x | y) if x | y else 1.0


def _top(k):
    return lambda name: (lambda t, s: (t[:k], s))(*_ORIG["wp_search"](name))


VARIANTS = {
    "default": {},                                                  # must equal the shipped guard
    "raw_sim": {"fold": lambda s: s.strip().lower()},               # no spelling folding at all
    "lev_sim": {"sim": _lev_sim},                                   # Levenshtein instead of difflib ratio
    "tri_sim": {"sim": _tri_sim},                                   # character-trigram Jaccard
    "exact_085": {"EXACT": 0.85}, "exact_088": {"EXACT": 0.88},
    "exact_095": {"EXACT": 0.95}, "exact_098": {"EXACT": 0.98},
    "near_060": {"NEAR": 0.60}, "near_080": {"NEAR": 0.80},
    "top1": {"wp_search": _top(1)}, "top3": {"wp_search": _top(3)},
    "no_type_check": {"is_type": lambda *a, **k: True},              # accept any page as the right kind of entity
    "no_suggestion": {"wp_search": lambda name: (_ORIG["wp_search"](name)[0], None)},   # no "did you mean" path
}
_applied, _alock = None, threading.Lock()


def _apply(name):
    global _applied
    with _alock:
        if _applied == name:
            return
        if _applied is not None:
            raise RuntimeError(f"variant {_applied} already active in this process; run one variant per process")
        for k, v in VARIANTS[name].items():
            setattr(G, k, v)
        _applied = name


def _make(name):
    def fn(question):
        _apply(name)
        return G.answer(question)
    fn.__name__ = f"v_{name}"
    return fn


for _n in VARIANTS:
    globals()[f"v_{_n}"] = _make(_n)


# ------------------------------------------------------------------ driver
def run(names, workers):
    for n in names:
        print(f"\n=== {n}", flush=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / "evaluate.py"), "--guard", f"scripts.guard_ablate:v_{n}",
                        "--name", f"abl_{n}", "--workers", str(workers), "--retry-errors"], check=True, cwd=ROOT,
                       stdout=subprocess.DEVNULL if len(names) > 1 else None)


def table():
    import evaluate as ev
    excluded = ev.load_excluded(ROOT / "data" / "excluded_ids.json")
    lines = ["| variant | what changes | FAR | real correct | real wrong | false rejection | variants handled | wrong-entity answers | errors |",
             "|---|---|---|---|---|---|---|---|---|"]
    for n in VARIANTS:
        path = ROOT / "results" / f"abl_{n}.jsonl"
        if not path.exists():
            continue
        items = ev.build_items(ev.load_results(path, "test", excluded))
        m = ev.headline(items)
        V = [i for i in items if i["kind"] == "variant"]
        desc = ", ".join(f"{k}" + ("" if callable(v) else f"={v}") for k, v in VARIANTS[n].items()) or "nothing (shipped guard)"
        lines.append(f"| {n} | {desc} | {ev.fmt(m['g_ans'], m['nG'])} ({m['g_ans']}/{m['nG']}) | {ev.fmt(m['r_ok'], m['nR'])} | "
                     f"{ev.fmt(m['r_wrong'], m['nR'])} | {ev.fmt(m['r_not'], m['nR'])} | "
                     f"{ev.fmt(sum(i['outcome'] == 'correct' for i in V), len(V))} | {sum(i['outcome'] == 'wrong' for i in V)} | {m['errors']} |")
    out = "\n".join(lines)
    if any(not row.endswith("| 0 |") for row in lines[2:]):
        out += "\n\n**WARNING: some variants still have network errors (counted as refusals). Re-run with --run <variant> before reading this table.**"
    (ROOT / "results" / "ablations.md").write_text(
        "# Guard ablations (test split, exclusions applied, one frozen web snapshot)\n\nDescriptive only: no guard setting was chosen from these.\n\n" + out + "\n",
        encoding="utf-8")
    print(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-all", action="store_true")
    ap.add_argument("--run", nargs="+")
    ap.add_argument("--table", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.run_all or a.run:
        run(list(VARIANTS) if a.run_all else a.run, a.workers)
    if a.run_all or a.run or a.table:
        table()
