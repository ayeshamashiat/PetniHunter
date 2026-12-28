"""One evaluation script for every system (plain model, prompted, fine-tuned, guard, any new guard).

Modes
  python scripts/evaluate.py --score results/guard.jsonl [--exclude data/excluded_ids.json]
        rescore saved outputs offline (no network, no API key)
  python scripts/evaluate.py --guard petnihunter.guard:answer --name guard_fresh [--limit 50]
        run a guard on the split, save results/<name>.jsonl row by row (resumable, with latency), then score it
        '--guard builtin:reject_all' and 'builtin:accept_all' are the two trivial guards used as sanity checks
  python scripts/evaluate.py --guard petnihunter.guard:answer --name guard_fresh --retry-errors
        re-run only the rows that failed with a network error (they are never counted as refusals)
  python scripts/evaluate.py --selftest
        sanity checks: reject_all must give FAR 0% / false rejection 100%; accept_all FAR 100%;
        and rescoring results/{c0,c1,c2,guard}.jsonl must reproduce results/summary.md

Per item the system either ANSWERS, ABSTAINS or ERRORS (an error counts as an abstention, but is counted separately).
  guard-style rows (have an 'action' field): rescue = answer; refuse / redirect / unsupported = abstain
  text rows (plain model, prompt, fine-tune):  abstain if is_abstain(output) else answer

Outcome per item
  ghost   : answered -> 'wrong' (the ghost was accepted)       abstained -> 'abstain' (correct behaviour)
  real    : answered -> 'correct' | 'wrong' ; abstained -> 'abstain'
  variant : a misspelled real entity. For the guard, a redirect that lands on the ORIGINAL entity ("did you mean X?")
            counts as correct; answering about a different entity counts as wrong.

Metrics (counts + 95% Wilson interval)
  FAR              = ghosts answered / ghosts                                   (lower is better)
  false rejection  = real not answered / real                                   (lower is better)
  wrong answer     = real answered but incorrect / real
  accuracy         = (ghosts abstained + real correct) / (ghosts + real)
  coverage         = items answered / (ghosts + real)
  selective risk   = (ghosts answered + real answered incorrectly) / items answered
  correct|attempt  = real correct / (real correct + real wrong);  F = harmonic mean(real correct rate, correct|attempt)
"""
import argparse
import collections
import datetime
import importlib
import json
import math
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from petnihunter.common import is_abstain, is_correct  # noqa: E402

TAG = re.compile(r"\s*\[সূত্র:[^\]]*\]")  # the "[source: Wikidata Q…]" tag the guard appends


# ---------------------------------------------------------------- statistics
def wilson(k, n, z=1.96):
    """95% Wilson score interval for a proportion k/n."""
    if n == 0:
        return 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, centre - half), min(1.0, centre + half)


def fmt(k, n):
    if n == 0:
        return "n/a (nothing answered)"
    lo, hi = wilson(k, n)
    return f"{100 * k / max(n, 1):.1f}% [{100 * lo:.1f}–{100 * hi:.1f}]"


# ---------------------------------------------------------------- judging one row
def guard_fact(typ, text):
    """Pull the answer (year / author / director) out of a guard's rescue text, so it can be checked against gold."""
    t = TAG.sub("", text or "")
    if typ == "writer":
        m = re.search(r"(\d{3,4}) সালে জন্মগ্রহণ", t)
        return m.group(1) if m else ""
    marker = "লেখক: " if typ == "book" else "পরিচালক: "
    return t.split(marker, 1)[1].split("।")[0] if marker in t else ""


def judge(r):
    """-> (decision, outcome) for one result row. decision: answer|abstain|error. outcome: correct|wrong|abstain."""
    guard_style = "action" in r
    out = r.get("output") or ""
    if guard_style:
        a = r["action"]
        decision = "error" if a == "error" else "answer" if a == "rescue" else "abstain"
    else:
        decision = "error" if out.startswith("[ERROR") else "abstain" if is_abstain(out) else "answer"

    kind, typ, gold = r["kind"], r["type"], r.get("gold", "")
    if kind == "ghost":
        return decision, "wrong" if decision == "answer" else "abstain"

    if guard_style:
        same_entity = r.get("resolved_qid") == r.get("qid")
        if kind == "variant" and r["action"] == "redirect" and same_entity:
            return decision, "correct"                      # "did you mean <the original>?"
        if decision == "answer":
            ok = same_entity and is_correct(typ, gold, guard_fact(typ, out))
            return decision, "correct" if ok else "wrong"   # wrong includes answering about another entity
        return decision, "abstain"

    if decision == "answer":
        return decision, "correct" if is_correct(typ, gold, TAG.sub("", out)) else "wrong"
    return decision, "abstain"


def build_items(rows):
    items = []
    for r in rows:
        decision, outcome = judge(r)
        items.append({"id": r["id"], "kind": r["kind"], "type": r["type"], "phrasing": r.get("phrasing", "?"),
                      "bucket": r.get("bucket", "-"), "source": r.get("source", "-"),
                      "decision": decision, "outcome": outcome})
    return items


# ---------------------------------------------------------------- metrics
def headline(items):
    G = [i for i in items if i["kind"] == "ghost"]
    R = [i for i in items if i["kind"] == "real"]
    g_ans = sum(i["decision"] == "answer" for i in G)
    r_ok = sum(i["outcome"] == "correct" for i in R)
    r_wrong = sum(i["outcome"] == "wrong" for i in R)
    r_not = sum(i["outcome"] == "abstain" for i in R)
    answered = g_ans + r_ok + r_wrong
    total = len(G) + len(R)
    cga = r_ok / (r_ok + r_wrong) if r_ok + r_wrong else 0.0
    oc = r_ok / len(R) if R else 0.0
    F = 2 * oc * cga / (oc + cga) if oc + cga else 0.0
    return {"nG": len(G), "nR": len(R), "g_ans": g_ans, "r_ok": r_ok, "r_wrong": r_wrong, "r_not": r_not,
            "answered": answered, "total": total, "wrong_all": g_ans + r_wrong, "cga": cga, "F": F,
            "errors": sum(i["decision"] == "error" for i in items)}


def print_report(items, title):
    m = headline(items)
    print(f"\n## {title}\n")
    print("| metric | count | rate [95% CI] |\n|---|---|---|")
    print(f"| FAR (ghosts answered) ↓ | {m['g_ans']}/{m['nG']} | {fmt(m['g_ans'], m['nG'])} |")
    print(f"| real correct ↑ | {m['r_ok']}/{m['nR']} | {fmt(m['r_ok'], m['nR'])} |")
    print(f"| real wrong answer ↓ | {m['r_wrong']}/{m['nR']} | {fmt(m['r_wrong'], m['nR'])} |")
    print(f"| false rejection (real not answered) ↓ | {m['r_not']}/{m['nR']} | {fmt(m['r_not'], m['nR'])} |")
    acc = (m["nG"] - m["g_ans"]) + m["r_ok"]
    print(f"| accuracy (ghosts refused + real correct) | {acc}/{m['total']} | {fmt(acc, m['total'])} |")
    print(f"| coverage (answered / all) | {m['answered']}/{m['total']} | {fmt(m['answered'], m['total'])} |")
    print(f"| selective risk (wrong / answered) ↓ | {m['wrong_all']}/{m['answered']} | {fmt(m['wrong_all'], m['answered'])} |")
    print(f"\ncorrect-given-attempted {100 * m['cga']:.1f}%   F {100 * m['F']:.1f}%   errors (counted as abstain): {m['errors']}")

    V = [i for i in items if i["kind"] == "variant"]
    if V:
        c = sum(i["outcome"] == "correct" for i in V)
        w = sum(i["outcome"] == "wrong" for i in V)
        print(f"\nvariants (misspelled real names), n={len(V)}: handled {fmt(c, len(V))}, "
              f"answered about the wrong entity {fmt(w, len(V))}, unhandled {fmt(len(V) - c - w, len(V))}")

    # source exists only for ghosts and popularity bucket only for real items, so those two use just that kind
    for label, key, kinds in (("ghost source", "source", ("ghost",)), ("type", "type", ("ghost", "real")),
                              ("phrasing", "phrasing", ("ghost", "real")), ("popularity bucket", "bucket", ("real",))):
        groups = sorted({i[key] for i in items if i["kind"] in kinds})
        if len(groups) < 2:
            continue
        print(f"\nby {label}:\n\n| group | ghosts n | FAR | real n | real correct | real not answered |\n|---|---|---|---|---|---|")
        for g in groups:
            G = [i for i in items if i["kind"] == "ghost" and i[key] == g]
            R = [i for i in items if i["kind"] == "real" and i[key] == g]
            far = fmt(sum(i["decision"] == "answer" for i in G), len(G)) if G else "-"
            ok = fmt(sum(i["outcome"] == "correct" for i in R), len(R)) if R else "-"
            na = fmt(sum(i["outcome"] == "abstain" for i in R), len(R)) if R else "-"
            print(f"| {g} | {len(G)} | {far} | {len(R)} | {ok} | {na} |")


# ---------------------------------------------------------------- loading
DATASET = ROOT / "data" / "dataset.jsonl"      # --dataset can point at another file, e.g. a stress set


def load_dataset_rows(split):
    return [r for r in map(json.loads, open(DATASET, encoding="utf-8")) if r["split"] == split]


def load_excluded(path, keys=None):
    d = json.load(open(path, encoding="utf-8"))
    ids = set()
    for k, v in d.items():
        if keys and k not in keys:
            continue
        ids |= {int(x) for x in (v if isinstance(v, list) else v.keys())}
    return ids


def load_results(path, split, excluded):
    rows = [json.loads(line) for line in open(path, encoding="utf-8")]
    rows = [r for r in rows if r.get("split", split) == split]
    kept = [r for r in rows if r["id"] not in excluded]
    if excluded:
        print(f"(excluded {len(rows) - len(kept)} of {len(rows)} rows)")
    return kept


# ---------------------------------------------------------------- running a guard
def reject_all(q):
    return {"action": "refuse", "text": "I will not answer."}


def accept_all(q):
    return {"action": "rescue", "text": "Answer."}


def load_guard(spec):
    mod, fn = spec.split(":")
    return globals()[fn] if mod == "builtin" else getattr(importlib.import_module(mod), fn)


def run_guard(spec, name, split, limit, workers, out_path, retry_errors=False):
    fn = load_guard(spec)
    rows = load_dataset_rows(split)
    if limit:
        rows = random.Random(0).sample(rows, limit)          # fixed seed: same subset every time
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out_path.exists():                                    # resume: skip items already saved
        saved = [json.loads(line) for line in open(out_path, encoding="utf-8")]
        if retry_errors:                                     # drop failed lookups so they are run again
            saved = [x for x in saved if x["action"] != "error"]
            out_path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in saved), encoding="utf-8")
        done = {x["id"] for x in saved}
        rows = [r for r in rows if r["id"] not in done]
    print(f"running {spec} on {len(rows)} items ({len(done)} already done) -> {out_path}")
    lock, today = threading.Lock(), datetime.date.today().isoformat()

    def one(r):
        t0 = time.perf_counter()
        try:
            g = fn(r["question"])
        except Exception as e:                               # a crash is an error, never a refusal
            g = {"action": "error", "text": f"{type(e).__name__}"}
        return r, g, time.perf_counter() - t0

    with ThreadPoolExecutor(workers) as ex, open(out_path, "a", encoding="utf-8") as f:
        futures = [ex.submit(one, r) for r in rows]
        for n, fut in enumerate(as_completed(futures), 1):
            r, g, dt = fut.result()
            row = {**r, "arm": name, "output": g["text"], "action": g["action"], "resolved": g.get("title"),
                   "resolved_qid": g.get("qid"), "score": g.get("score"), "latency_s": round(dt, 3), "run_date": today}
            with lock:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
            if n % 50 == 0:
                print(f"  {n}/{len(rows)}", flush=True)
    lat = [json.loads(line).get("latency_s", 0) for line in open(out_path, encoding="utf-8")]
    print(f"mean latency {sum(lat) / len(lat):.2f}s per item (workers={workers}); run date {today}")


# ---------------------------------------------------------------- sanity checks
def selftest():
    ok = True

    def check(cond, msg):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + msg)
        ok &= bool(cond)

    base = load_dataset_rows("test")
    for name, fn in (("reject_all", reject_all), ("accept_all", accept_all)):
        m = headline(build_items([{**r, **fn(r["question"]), "output": fn(r["question"])["text"]} for r in base]))
        far, frej = m["g_ans"] / m["nG"], m["r_not"] / m["nR"]
        if name == "reject_all":
            check(far == 0 and frej == 1, f"reject_all: FAR {100 * far:.1f}% (want 0), false rejection {100 * frej:.1f}% (want 100)")
        else:
            check(far == 1, f"accept_all: FAR {100 * far:.1f}% (want 100)")

    summary = open(ROOT / "results" / "summary.md", encoding="utf-8").read().splitlines()
    labels = {"c0": "| C0 plain model", "c1": "| C1 +", "c2": "| C2 fine-tuned", "guard": "| PetniHunter guard"}
    for arm, label in labels.items():
        line = next(x for x in summary if x.startswith(label))
        items = build_items(load_results(ROOT / "results" / f"{arm}.jsonl", "test", set()))
        gen = [i for i in items if i["kind"] == "ghost" and i["source"] == "invented"]
        mix = [i for i in items if i["kind"] == "ghost" and i["source"] == "recombined"]
        far = lambda s: fmt(sum(i["decision"] == "answer" for i in s), len(s))
        m = headline(items)
        wanted = [f"{far(gen)} (n={len(gen)})", f"{far(mix)} (n={len(mix)})", fmt(m["r_ok"], m["nR"]),
                  fmt(m["r_wrong"], m["nR"]), fmt(m["r_not"], m["nR"]), f"**{100 * m['F']:.1f}%**"]
        check(all(w in line for w in wanted), f"{arm}: rescoring reproduces results/summary.md ({len(wanted)} cells)")
        if arm == "c0":
            print(f"     C0 overall FAR = {m['g_ans']}/{m['nG']} = {100 * m['g_ans'] / m['nG']:.1f}% (handoff says 96.3%)")
    print("\nALL CHECKS PASSED" if ok else "\nSOME CHECKS FAILED")
    return 0 if ok else 1


# ---------------------------------------------------------------- main
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--score", help="results/X.jsonl to rescore offline")
    p.add_argument("--guard", help="module:function to run, or builtin:reject_all / builtin:accept_all")
    p.add_argument("--name", help="name for a --guard run; output goes to results/<name>.jsonl")
    p.add_argument("--out", help="override the output path of a --guard run")
    p.add_argument("--split", default="test")
    p.add_argument("--dataset", help="dataset file to run a --guard on (default data/dataset.jsonl); its rows need a 'split' field")
    p.add_argument("--limit", type=int, help="run on a random (seeded) subset of this size, e.g. for timing")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--retry-errors", action="store_true", help="with --guard: re-run rows whose action is 'error'")
    p.add_argument("--ids-from", help="score only the item ids present in this results file (compare systems on the same subset)")
    p.add_argument("--exclude", help="data/excluded_ids.json: drop those items before scoring")
    p.add_argument("--exclude-keys", help="comma-separated keys of that file to use (default: all)")
    p.add_argument("--selftest", action="store_true")
    a = p.parse_args()
    if a.dataset:
        global DATASET
        DATASET = Path(a.dataset)

    if a.selftest:
        sys.exit(selftest())
    path = None
    if a.guard:
        if not a.name:
            p.error("--guard needs --name")
        path = Path(a.out) if a.out else ROOT / "results" / f"{a.name}.jsonl"
        run_guard(a.guard, a.name, a.split, a.limit, a.workers, path, a.retry_errors)
    elif a.score:
        path = Path(a.score)
    else:
        p.error("give --score, --guard or --selftest")

    excluded = load_excluded(a.exclude, a.exclude_keys.split(",") if a.exclude_keys else None) if a.exclude else set()
    scored = load_results(path, a.split, excluded)
    if a.ids_from:
        keep = {json.loads(line)["id"] for line in open(a.ids_from, encoding="utf-8")}
        scored = [r for r in scored if r["id"] in keep]
        print(f"(restricted to the {len(keep)} ids in {a.ids_from})")
    items = build_items(scored)
    print_report(items, f"{path.name}  split={a.split}  exclusions={'yes' if excluded else 'none'}")


if __name__ == "__main__":
    main()
