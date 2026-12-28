"""Stress sets for the guard. They never touch the frozen dataset (data/dataset.jsonl); they are written to data/stress/.
All items come from REAL TEST entities (excluded ids removed). Seeded, so rebuilding gives identical files.

  S1 cross-type probes  : an entity asked as the WRONG kind (a writer as a book/film; a book/film as a person).
                          kind='ghost' for scoring: the right behaviour is NOT to answer.
  S3 metamorphic        : a real question with a meaning-preserving change. kind='real' with the original gold; the guard
                          should behave exactly as it did on the original question (checked in notes/stress_report.py).
                          transforms: spaces (double space inside the name), nfd (decomposed vowel signs),
                          curly (curly quotes round book/film titles), zwnj (invisible joiner in the name)

usage: python scripts/make_stress.py   ->  data/stress/s1_cross_type.jsonl, data/stress/s3_metamorphic.jsonl, data/stress/SHA256.txt
"""
import hashlib
import json
import random
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from petnihunter.common import question  # noqa: E402

rng = random.Random(17)
ex = json.load(open(ROOT / "data" / "excluded_ids.json"))
skip = set(ex["no_gold"]) | set(ex["foreign_script_ghosts"]) | {int(k) for k in ex["ghost_is_real"]}
real = [r for r in map(json.loads, open(ROOT / "data" / "dataset.jsonl", encoding="utf-8"))
        if r["split"] == "test" and r["kind"] == "real" and r["id"] not in skip]
by_type = {t: [r for r in real if r["type"] == t] for t in ("writer", "book", "film")}
out_dir = ROOT / "data" / "stress"
out_dir.mkdir(exist_ok=True)

# ---- S1: cross-type probes (writer->book, writer->film, book->writer, film->writer; 40 each)
s1 = []
for src, dst in (("writer", "book"), ("writer", "film"), ("book", "writer"), ("film", "writer")):
    for r in rng.sample(by_type[src], 40):
        s1.append({"id": 900000 + len(s1), "split": "stress", "kind": "ghost", "type": dst, "bn": r["bn"], "phrasing": "A",
                   "question": question(dst, r["bn"], "A"), "source": f"{src}_asked_as_{dst}", "orig_id": r["id"], "orig_type": src})

# ---- S3: metamorphic variants of real questions (50 each)
def spaces(name):
    parts = name.split(" ")
    return "  ".join(parts) if len(parts) > 1 else name + " "

def nfd(name):
    return unicodedata.normalize("NFD", name)

def zwnj(name):
    i = rng.randrange(1, max(2, len(name) - 1))
    return name[:i] + "‌" + name[i:]

s3 = []
for tname, fn in (("spaces", spaces), ("nfd", nfd), ("zwnj", zwnj), ("curly", None)):
    pool = {"curly": [r for r in real if r["type"] in ("book", "film")],
            "nfd": [r for r in real if nfd(r["bn"]) != r["bn"]]}.get(tname, real)    # nfd only where it changes the name
    for r in rng.sample(pool, 50):
        q = question(r["type"], fn(r["bn"]) if fn else r["bn"], r["phrasing"])
        if tname == "curly":
            q = q.replace("'" + r["bn"] + "'", "‘" + r["bn"] + "’")
        s3.append({**{k: r[k] for k in ("type", "gold", "qid", "phrasing", "bucket")}, "id": 910000 + len(s3), "split": "stress",
                   "kind": "real", "bn": r["bn"], "question": q, "source": tname, "orig_id": r["id"]})
        assert s3[-1]["question"] != r["question"], (tname, r["bn"])

hashes = []
for name, rows in (("s1_cross_type.jsonl", s1), ("s3_metamorphic.jsonl", s3)):
    p = out_dir / name
    p.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    hashes.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  data/stress/{name}  ({len(rows)} items)")
(out_dir / "SHA256.txt").write_text("\n".join(hashes) + "\n")
print("\n".join(hashes))
