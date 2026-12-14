"""Second source for book gold answers: ebanglalibrary catalog (HF dataset 0xmezbah/bangla-literary-corpus, CC-BY-NC-4.0).
Which real test books have a catalog author that disagrees with Wikidata gold?  Needs notes/catalog.csv (catalog/catalog.csv from the HF repo)."""
import csv, json
from petnihunter.common import fold
cat = {fold(r["title"]): r for r in csv.DictReader(open("notes/catalog.csv", encoding="utf-8")) if r["author"]}
rows = [json.loads(l) for l in open("data/dataset.jsonl", encoding="utf-8")]
n = agree = 0; dis = []
for r in rows:
    if r["split"] == "test" and r["kind"] == "real" and r["type"] == "book" and fold(r["bn"]) in cat:
        n += 1; a = cat[fold(r["bn"])]["author"]
        if fold(r["gold"]) in fold(a) or fold(a) in fold(r["gold"]) or set(fold(a).split()) & set(fold(r["gold"]).split()) >= set(fold(r["gold"]).split()):
            agree += 1
        else:
            dis.append((r["id"], r["bn"], r["gold"], a))
print(f"real test books found in catalog: {n};  author agrees with Wikidata gold: {agree};  disagree: {len(dis)}")
for d in dis: print("  id %s | %s | Wikidata gold: %s | catalog author: %s" % d)
