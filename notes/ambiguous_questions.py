"""How many test questions are ambiguous: identical question text, different Wikidata entities / different gold?
Run: python notes/ambiguous_questions.py"""
import collections, json
rows = [json.loads(l) for l in open("data/dataset.jsonl", encoding="utf-8")]
test = [r for r in rows if r["split"] == "test" and r["kind"] == "real"]
by_q = collections.defaultdict(list)
for r in test:
    by_q[(r["type"], r["bn"])].append(r)
groups = [v for v in by_q.values() if len({x["qid"] for x in v}) > 1]
diff_gold = [v for v in groups if len({x["gold"] for x in v}) > 1]
items = sum(len(v) for v in groups)
print(f"real test items: {len(test)}")
print(f"names shared by >=2 different entities: {len(groups)} names covering {items} items ({100*items/len(test):.1f}%)")
print(f"  of which the gold answers differ: {len(diff_gold)} names, {sum(len(v) for v in diff_gold)} items")
print("by type:", dict(collections.Counter(v[0]['type'] for v in groups)))
for v in groups[:6]:
    print("  ", v[0]["bn"], [(x["id"], x["qid"], x["gold"]) for x in v])
# same, but for the whole dataset: any train/test name collisions with different entities
print("\nguard action on these items (saved run):")
g = {json.loads(l)["id"]: json.loads(l) for l in open("results/guard.jsonl", encoding="utf-8")}
c = collections.Counter(g[x["id"]]["action"] for v in groups for x in v)
print(dict(c))
