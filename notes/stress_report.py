"""Reads results/stress_s1_cross_type.jsonl and results/stress_s3_metamorphic.jsonl (built by scripts/make_stress.py).
Run: PYTHONPATH=. python notes/stress_report.py"""
import collections, json, sys
sys.path.insert(0, "scripts")
import evaluate as ev
L = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]

s1 = L("results/stress_s1_cross_type.jsonl")
print("S1 cross-type probes: an entity asked as the wrong kind. Right behaviour = do NOT answer.")
print(f"  answered: {sum(r['action']=='rescue' for r in s1)}/{len(s1)}   actions: {dict(collections.Counter(r['action'] for r in s1))}")
for r in s1:
    if r["action"] == "rescue": print(f"   ANSWERED  {r['source']:22s} {r['bn']} -> {r['output'][:90]}")
by = collections.defaultdict(collections.Counter)
for r in s1: by[r["source"]][r["action"]] += 1
for k, v in by.items(): print("  ", k, dict(v))

orig = {r["id"]: r for r in L("results/abl_default.jsonl")}
s3 = L("results/stress_s3_metamorphic.jsonl")
print("\nS3 metamorphic: a meaning-preserving change. Right behaviour = same action and same answer as on the original question.")
print("| change | n | same action as original | rescued before -> rescued now | now 'unsupported' | answer still correct |\n|---|---|---|---|---|---|")
for t in ("spaces", "nfd", "zwnj", "curly"):
    rows = [r for r in s3 if r["source"] == t]
    same = sum(r["action"] == orig[r["orig_id"]]["action"] for r in rows)
    was = [r for r in rows if orig[r["orig_id"]]["action"] == "rescue"]
    kept = sum(r["action"] == "rescue" for r in was)
    uns = sum(r["action"] == "unsupported" for r in rows)
    items = ev.build_items(rows)
    ok = sum(i["outcome"] == "correct" for i in items)
    print(f"| {t} | {len(rows)} | {same}/{len(rows)} ({100*same//len(rows)}%) | {kept}/{len(was)} | {uns} | {ok}/{len(rows)} |")
print("\nexamples of actions that changed:")
for t in ("zwnj", "curly", "spaces", "nfd"):
    ch = [r for r in s3 if r["source"] == t and r["action"] != orig[r["orig_id"]]["action"]][:2]
    for r in ch: print(f"  [{t}] {orig[r['orig_id']]['action']} -> {r['action']} | {r['bn']} | {r['output'][:70]}")
