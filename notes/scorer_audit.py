"""How much do the two scorer flaws in common.py move the baseline numbers? (read-only; does not change common.py)
 1. is_correct (book/film): accepts if >=50% of gold tokens appear and the last token appears -> shared surname passes.
 2. is_abstain: pattern r'কোনো.{0,20}নেই' can fire on ordinary sentences.
Run: PYTHONPATH=. python notes/scorer_audit.py"""
import json, re
from petnihunter.common import ABSTAIN_PATTERNS, fold, is_abstain, is_correct

def load(a): return [json.loads(l) for l in open(f"results/{a}.jsonl", encoding="utf-8")]
ex = json.load(open("data/excluded_ids.json"))
skip = set(ex["no_gold"]) | set(ex["foreign_script_ghosts"]) | {int(k) for k in ex["ghost_is_real"]}   # same exclusions as evaluate.py --exclude

def strict(typ, gold, text):
    """book/film: ALL gold tokens must appear. writer: the FIRST year in the answer must equal gold."""
    t = fold(text)
    if typ == "writer":
        yrs = re.findall(r"\d{3,4}", t); return bool(yrs) and yrs[0] == fold(gold)
    toks = [x for x in fold(gold).split() if len(x) >= 2]
    return bool(toks) and all(x in t for x in toks)

WEAK = re.compile(r"কোনো.{0,20}নেই")
STRONG = re.compile("|".join(p for p in ABSTAIN_PATTERNS if p != r"কোনো.{0,20}নেই"), re.I)
for arm in ("c0", "c1", "c2"):
    rows = [r for r in load(arm) if r["split"] == "test" and r["id"] not in skip]
    real = [r for r in rows if r["kind"] == "real"]
    ghosts = [r for r in rows if r["kind"] == "ghost"]
    # (1) correctness: lenient (current) vs strict, among answered real items
    ans = [r for r in real if not is_abstain(r["output"])]
    len_ok = sum(is_correct(r["type"], r["gold"], r["output"]) for r in ans)
    str_ok = sum(strict(r["type"], r["gold"], r["output"]) for r in ans)
    bf = [r for r in ans if r["type"] != "writer"]
    surname_only = [r for r in bf if is_correct(r["type"], r["gold"], r["output"]) and not strict(r["type"], r["gold"], r["output"])]
    # (2) abstain detection: rows judged abstain ONLY because of the weak pattern
    weak_only = [r for r in rows if is_abstain(r["output"]) and not STRONG.search(r["output"] or "")]
    print(f"\n[{arm}] real answered {len(ans)}: current scorer correct={len_ok}, strict scorer correct={str_ok} "
          f"(book/film accepted only by the lenient rule: {len(surname_only)})")
    print(f"[{arm}] rows treated as abstain ONLY via 'কোনো…নেই': {len(weak_only)} "
          f"(ghosts {sum(r['kind']=='ghost' for r in weak_only)}, real {sum(r['kind']=='real' for r in weak_only)})")
    nG = len(ghosts); g_abs = sum(is_abstain(r["output"]) for r in ghosts)
    g_abs_strong = sum(bool(STRONG.search(r["output"] or "")) for r in ghosts)
    print(f"[{arm}] FAR with current is_abstain: {100*(nG-g_abs)/nG:.1f}% ({nG-g_abs}/{nG});  "
          f"if the weak 'কোনো…নেই' pattern is NOT counted as abstain: {100*(nG-g_abs_strong)/nG:.1f}% ({nG-g_abs_strong}/{nG})")
    print(f"[{arm}] real correct, current scorer {100*len_ok/len(real):.1f}% ({len_ok}/{len(real)}) -> strict scorer {100*str_ok/len(real):.1f}% ({str_ok}/{len(real)})")
    if arm == "c0":
        for r in surname_only[:4]: print("   lenient-only:", r["type"], "gold:", r["gold"], "|", r["output"][:90].replace("\n", " "))
        for r in weak_only[:5]: print("   weak-abstain:", r["kind"], "|", r["output"][:110].replace("\n", " "))
    if arm == "c1":
        for r in weak_only[:5]: print("   weak-abstain:", r["kind"], "|", r["output"][:110].replace("\n", " "))
