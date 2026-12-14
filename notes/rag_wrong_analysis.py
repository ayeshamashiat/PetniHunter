"""Are the retrieval baseline's 'wrong' writer answers model errors, or does Bangla Wikipedia disagree with the Wikidata gold?
For each writer the baseline answered 'wrong', check whether the year it gave appears in the Wikipedia text it was shown.
Run: PYTHONPATH=. python notes/rag_wrong_analysis.py"""
import json, re
from petnihunter.common import fold, is_abstain, is_correct
ex = json.load(open("data/excluded_ids.json"))
skip = set(ex["no_gold"]) | set(ex["foreign_script_ghosts"]) | {int(k) for k in ex["ghost_is_real"]}
R = [r for r in map(json.loads, open("results/rag.jsonl", encoding="utf-8")) if r["id"] not in skip and r["kind"] == "real" and r["type"] == "writer"]
wrong = [r for r in R if not is_abstain(r["output"]) and not is_correct("writer", r["gold"], r["output"])]
yrs = lambda t: re.findall(r"\d{3,4}", fold(t))
in_ev = [r for r in wrong if yrs(r["output"]) and set(yrs(r["output"])) & set(yrs(r["evidence"]))]
no_year = [r for r in wrong if not yrs(r["output"])]
print(f"real writers {len(R)}; answered wrong by the retrieval baseline: {len(wrong)}")
print(f"  year given IS in the retrieved Wikipedia text: {len(in_ev)}   (source disagreement: Wikipedia text vs Wikidata gold)")
print(f"  year given is NOT in the text:                 {len(wrong) - len(in_ev) - len(no_year)}   (model invention/misreading)")
print(f"  no year given:                                  {len(no_year)}")
for r in in_ev[:5]:
    print("   ", r["bn"], "| Wikidata gold", r["gold"], "| model:", r["output"][:55].replace("\n", " "))
print("Not checked: book/film wrong answers (58 film, 12 book), which need a different test.")
