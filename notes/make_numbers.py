"""Regenerates results/day1_numbers.md from the saved results. Nothing is typed by hand.
Run: PYTHONPATH=. python notes/make_numbers.py"""
import collections, datetime, json, subprocess, sys
sys.path.insert(0, "scripts")
import evaluate as ev

out = [f"# Numbers for the paper (generated {datetime.date.today()} by notes/make_numbers.py)\n"]
out.append("Test split only. 'excl.' = 41 items removed via data/excluded_ids.json (6 no-gold items, 34 foreign-script ghosts, 1 ghost that is a real book).\n")
out.append("## 1. Provenance\n")
out.append("```\n" + open("data/SPLIT_SHA256.txt").read().replace("  ", "  ") + "```")
fresh = [json.loads(l) for l in open("results/guard_fresh.jsonl", encoding="utf-8")]
out.append(f"\nresults/guard_fresh.jsonl: {len(fresh)} rows; run dates {dict(collections.Counter(r['run_date'] for r in fresh))} "
           f"(first pass 2026-12-10, rows that failed with a network error re-run 2026-12-14). Actions: {dict(collections.Counter(r['action'] for r in fresh))}\n")

excluded = ev.load_excluded("data/excluded_ids.json")
arms = [("c0", "C0 plain Qwen3.5-4B"), ("c1", "C1 + 'say if unsure'"), ("c2", "C2 R-Tuning fine-tune"),
        ("rag", "Retrieval-augmented Qwen3.5-4B (same search as the guard)"),
        ("guard", "PetniHunter (saved run)"), ("guard_fresh", "PetniHunter (fresh run, Dec 2026)")]
for title, ex in (("2. Main table, all test items", set()), ("3. Main table, with exclusions", excluded)):
    out.append(f"## {title}\n")
    out.append("| system | FAR (ghosts answered) | real correct | real wrong | real not answered | accuracy | coverage | selective risk | F |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    for arm, label in arms:
        m = ev.headline(ev.build_items(ev.load_results(f"results/{arm}.jsonl", "test", ex)))
        acc = (m["nG"] - m["g_ans"]) + m["r_ok"]
        out.append(f"| {label} | {ev.fmt(m['g_ans'], m['nG'])} ({m['g_ans']}/{m['nG']}) | {ev.fmt(m['r_ok'], m['nR'])} | {ev.fmt(m['r_wrong'], m['nR'])} | "
                   f"{ev.fmt(m['r_not'], m['nR'])} | {ev.fmt(acc, m['total'])} | {ev.fmt(m['answered'], m['total'])} | "
                   f"{ev.fmt(m['wrong_all'], m['answered'])} | {100*m['F']:.1f} |")
    out.append("")

# fresh vs saved
a = {json.loads(l)["id"]: json.loads(l) for l in open("results/guard.jsonl", encoding="utf-8")}
b = {r["id"]: r for r in fresh}
chg = [i for i in a if a[i]["action"] != b[i]["action"]]
out.append("## 4. Saved run vs fresh run (Wikipedia/Wikidata are live, so small drift is expected)\n")
out.append(f"{len(chg)} of {len(a)} items changed action ({100*len(chg)/len(a):.2f}%): " +
           str(dict(collections.Counter((a[i]['kind'], a[i]['action'], b[i]['action']) for i in chg))) + "\n")

# hard-ghost subset
g = [r for r in fresh if r["kind"] == "ghost" and r["id"] not in excluded]
near = [r for r in g if (r["score"] or 0) >= 0.70]
k = sum(r["action"] == "rescue" for r in near)
out.append("## 5. FAR on the ghosts that are actually close to a real title (best similarity >= 0.70)\n")
out.append(f"{len(near)} of {len(g)} ghosts (excl.) are that close; the guard answered {k}: FAR {ev.fmt(k, len(near))}. "
           f"The other {len(g)-len(near)} ghosts have no real title within 0.70, so refusing them is trivial.\n")

def run(cmd, env=None):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, env={**__import__('os').environ, "PYTHONPATH": "."}).stdout
for title, cmd in (("6. Ghost similarity to real titles (circularity check)", "python notes/ghost_similarity.py results/guard_fresh.jsonl | head -16"),
                   ("7. Why real items are not answered (saved run)", "python notes/film_failures.py | head -16"),
                   ("6b. Retrieval baseline: are its 'wrong' answers model errors or source disagreement?", "python notes/rag_wrong_analysis.py"),
                   ("6c. Stress tests: cross-type probes and meaning-preserving changes (data/stress/)", "python notes/stress_report.py 2>&1 | grep -v excluded"),
                   ("8. Ambiguous questions (same name, different entity, different gold)", "python notes/ambiguous_questions.py"),
                   ("9. Scorer audit (flaws in common.py)", "python notes/scorer_audit.py | grep -v '^   '"),
                   ("10. Missing gold answers (Wikidata)", "python notes/gold_check.py"),
                   ("11. Book gold vs ebanglalibrary catalog", "python notes/catalog_check.py && python notes/catalog_disagreements.py")):
    out.append(f"## {title}\n\n```\n{run(cmd).strip()}\n```\n")
out.append("## 12. Guard ablations (test, exclusions applied, frozen web snapshot; descriptive only)\n\n" + open("results/ablations.md", encoding="utf-8").read().split("\n\n", 2)[2] + "\n")
open("results/day1_numbers.md", "w", encoding="utf-8").write("\n".join(out))
print("wrote results/day1_numbers.md", len("\n".join(out)), "chars")
