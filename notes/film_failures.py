"""Why does the guard not answer real items? Sorts every unanswered real test item into a category,
using the guard's own message text. Run: python notes/film_failures.py [results/guard.jsonl]"""
import collections, json, sys
path = sys.argv[1] if len(sys.argv) > 1 else "results/guard.jsonl"
ex = json.load(open("data/excluded_ids.json"))
skip = set(ex["no_gold"])
rows = [json.loads(l) for l in open(path, encoding="utf-8")]
real = [r for r in rows if r["kind"] == "real" and r["split"] == "test" and r["id"] not in skip]

def category(r):
    a, t = r["action"], r["output"]
    if a == "rescue": return None
    if a == "error": return "error (network, not a refusal)"
    if a == "redirect" and "একাধিক" in t: return "homonym: several matching pages, asks 'which one?'"
    if a == "redirect": return "did-you-mean: near match"
    if "প্রশ্নের ধরনের" in t: return "wrong-type page: exact title found, but not a writer/book/film"
    if "খুঁজে পাইনি" in t: return "not found on Bangla Wikipedia"
    return "other"

cats = collections.defaultdict(list)
for r in real:
    c = category(r)
    if c: cats[(r["type"], c)].append(r)
tot = collections.Counter(r["type"] for r in real)
print(f"{path}: {sum(len(v) for v in cats.values())} unanswered of {len(real)} real items (no-gold excluded)\n")
print("| type | category | n | share of that type's real items |\n|---|---|---|---|")
for (typ, c), v in sorted(cats.items(), key=lambda kv: (kv[0][0], -len(kv[1]))):
    print(f"| {typ} | {c} | {len(v)} | {100*len(v)/tot[typ]:.1f}% |")
print("\nExamples (3 per film category):")
for (typ, c), v in sorted(cats.items()):
    if typ == "film":
        for r in v[:3]:
            print(f"  [{c[:12]}] {r['bn']}  ->  {r.get('resolved')}  | {r['output'][:110]}")
d = [r for r in rows if r["bn"] == "দেবদাস"]
print("\nDevdas items:", [(r["id"], r["kind"], r["split"], r["qid"], r["gold"], r["action"]) for r in d])
