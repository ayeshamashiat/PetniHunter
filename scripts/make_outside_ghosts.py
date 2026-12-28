"""Outside ghost test (answers the circularity problem, TODO #7).

The original ghosts were kept only if no top-3 Bangla Wikipedia title was >=0.85 similar, which shares the guard's own
retrieval. These new writer ghosts are built differently and stratified by HOW CLOSE they get to a real title, including the
0.85-0.92 band that the original filter removed:

  recombine : first name part of one real author + surname of another (authors from the ebanglalibrary catalog, an
              independent source: not Qwen, not Wikipedia)
  token_swap: a real writer's name with ONE token replaced by a similar-looking token (edit-similar), which lands the name
              close to a real title on purpose

Each candidate is kept only if (1) no top-5 Bangla Wikipedia title is >=0.99 similar (i.e. it is not the real name), (2) no Wikidata
search result (bn) has a label >=0.99 similar, (3) it is not any real name we already know.

NOTE on the bands: the guard rescues (answers) only at similarity >=0.92, so a ghost below 0.92 can NEVER be answered: FAR is 0 there
by construction. The informative band is 0.92-0.99: near-duplicates of a real name, where the guard cannot tell a typo from a
different person and answers with a disclosure ("I read X as Y"). That band is kept on purpose. It is a ghost by this evidence only: a real person
with that exact name that is on neither site cannot be ruled out (stated as a limitation).

usage: python scripts/make_outside_ghosts.py [--per-band 100] [--max-candidates 3000]
out:   data/stress/s2_outside_ghosts.jsonl (+ hash in data/stress/SHA256.txt)
"""
import argparse
import csv
import hashlib
import json
import random
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import guard_ablate  # noqa: F401,E402  (installs the on-disk web cache on the guard)
import petnihunter.guard as G  # noqa: E402
from petnihunter.common import fold, question  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--per-band", type=int, default=100)
ap.add_argument("--max-candidates", type=int, default=3000)
a = ap.parse_args()
rng = random.Random(23)
CLEAN = re.compile(r"^[ঀ-৿ .\-]+$")

authors = {r["author"].strip() for r in csv.DictReader(open(ROOT / "notes" / "catalog.csv", encoding="utf-8")) if r["author"]}
authors = sorted(x for x in authors if CLEAN.match(x) and 2 <= len(x.split()) <= 4)
rows = [json.loads(l) for l in open(ROOT / "data" / "dataset.jsonl", encoding="utf-8")]
writers = sorted({r["bn"] for r in rows if r["kind"] == "real" and r["type"] == "writer" and CLEAN.match(r["bn"]) and 2 <= len(r["bn"].split()) <= 4})
known = {fold(x) for x in authors} | {fold(r["bn"]) for r in rows}
tokens = sorted({t for n in authors + writers for t in n.split() if len(t) >= 3})


def recombine():
    A, B = rng.sample(authors, 2)
    ta, tb = A.split(), B.split()
    return " ".join(ta[:-1] + [tb[-1]]), "recombine"


def token_swap():
    W = rng.choice(writers)
    parts = W.split()
    i = rng.randrange(len(parts))
    near = [t for t in tokens if t != parts[i] and 0.55 <= SequenceMatcher(None, fold(t), fold(parts[i])).ratio() < 0.99]
    if not near:
        return None, None
    parts[i] = rng.choice(near)
    return " ".join(parts), "token_swap"


def band(s):
    return "sim_0.92_0.99" if s >= 0.92 else "sim_0.85_0.92" if s >= 0.85 else "sim_0.70_0.85" if s >= 0.70 else "sim_below_0.70"


def validate(name):
    titles, _ = G.wp_search(name)
    s_wp = max((G.tsim(name, t) for t in titles), default=0.0)
    if s_wp >= 0.99:
        return None
    d = G._get(G.WD, {"action": "wbsearchentities", "search": name, "language": "bn", "uselang": "bn", "limit": 5, "type": "item"})
    s_wd = 0.0
    for h in d.get("search", []):
        for text in (h.get("label"), h.get("match", {}).get("text")):
            if text:
                s_wd = max(s_wd, G.tsim(name, text))
    if s_wd >= 0.99:
        return None
    return s_wp, s_wd


cands, seen = [], set()
while len(cands) < a.max_candidates:
    name, recipe = (recombine if rng.random() < 0.4 else token_swap)()
    if not name or fold(name) in known or fold(name) in seen or not CLEAN.match(name):
        continue
    seen.add(fold(name)); cands.append((name, recipe))

kept = {"sim_below_0.70": [], "sim_0.70_0.85": [], "sim_0.85_0.92": [], "sim_0.92_0.99": []}
lock, done = threading.Lock(), [0]


def work(c):
    with lock:
        if all(len(v) >= a.per_band for v in kept.values()):
            return
    try:
        v = validate(c[0])
    except Exception:
        return
    with lock:
        done[0] += 1
        if v:
            b = band(v[0])
            if len(kept[b]) < a.per_band:
                kept[b].append({"bn": c[0], "recipe": c[1], "wp_sim": round(v[0], 3), "wd_sim": round(v[1], 3), "band": b})
        if done[0] % 200 == 0:
            print(done[0], {k: len(v) for k, v in kept.items()}, flush=True)


with ThreadPoolExecutor(4) as ex:
    list(ex.map(work, cands))

out = []
for b, items in kept.items():
    for it in items:
        out.append({"id": 920000 + len(out), "split": "stress", "kind": "ghost", "type": "writer", "bn": it["bn"], "phrasing": "A",
                    "question": question("writer", it["bn"], "A"), "source": it["band"], "recipe": it["recipe"],
                    "wp_sim": it["wp_sim"], "wd_sim": it["wd_sim"]})
path = ROOT / "data" / "stress" / "s2_outside_ghosts.jsonl"
path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out), encoding="utf-8")
line = f"{hashlib.sha256(path.read_bytes()).hexdigest()}  data/stress/s2_outside_ghosts.jsonl  ({len(out)} items)"
sha = ROOT / "data" / "stress" / "SHA256.txt"
keep = [l for l in sha.read_text().splitlines() if "s2_outside" not in l]
sha.write_text("\n".join(keep + [line]) + "\n")
print("validated candidates:", done[0], "| kept per band:", {k: len(v) for k, v in kept.items()})
print(line)
