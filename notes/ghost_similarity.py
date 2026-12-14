"""Circularity check. The ghost generators keep a fake name only if no top-3 Bangla Wikipedia title is >=0.85 similar.
The guard rescues at >=0.92 and redirects at 0.70-0.92. How close do the saved ghosts actually get to real titles?
Run: PYTHONPATH=. python notes/ghost_similarity.py [results/guard.jsonl]"""
import collections, json, sys
path = sys.argv[1] if len(sys.argv) > 1 else "results/guard.jsonl"
ex = json.load(open("data/excluded_ids.json")); bad = set(ex["foreign_script_ghosts"])
g = [json.loads(l) for l in open(path, encoding="utf-8")]
g = [r for r in g if r["kind"] == "ghost" and r["split"] == "test"]
def band(s):
    return ">=0.92 (rescue zone)" if s >= .92 else "0.85-0.92" if s >= .85 else "0.70-0.85 (redirect zone)" if s >= .70 else "<0.70"
for label, rows in (("all test ghosts", g), ("excluding foreign-script ghosts", [r for r in g if r["id"] not in bad])):
    c = collections.Counter(band(r["score"] or 0) for r in rows); n = len(rows)
    print(f"\n{label} (n={n}): best similarity to any real title in the top-5 Wikipedia results")
    for b in (">=0.92 (rescue zone)", "0.85-0.92", "0.70-0.85 (redirect zone)", "<0.70"):
        print(f"   {b:28s} {c[b]:4d}  {100*c[b]/n:5.1f}%")
acted = collections.Counter((band(r["score"] or 0), r["action"]) for r in g)
print("\n(similarity band, guard action) for ghosts:", dict(acted))
print("\nghosts the guard did NOT refuse:")
for r in g:
    if r["action"] != "refuse": print("  ", r["action"], round(r["score"] or 0, 3), r["bn"], "|", r["type"], r.get("source"), "->", r.get("resolved"))
