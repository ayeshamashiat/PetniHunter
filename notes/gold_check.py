"""Why do 6 test items have no gold answer? Look the 5 entities up on Wikidata (read-only).
Run: python notes/gold_check.py   -> prints a table (copied into notes/gold_check.md)"""
import json, os, requests
from dotenv import load_dotenv
load_dotenv()
S = requests.Session()
S.headers["User-Agent"] = os.environ.get("PETNIHUNTER_UA", "PetniHunter/0.1 (research prototype)")
ex = json.load(open("data/excluded_ids.json"))
rows = {r["id"]: r for r in map(json.loads, open("data/dataset.jsonl", encoding="utf-8"))}
qids = {}
for i in ex["no_gold"]:
    if rows[i]["split"] == "test":
        qids.setdefault(rows[i]["qid"], []).append(i)

def wd(qid):
    d = S.get("https://www.wikidata.org/w/api.php", params={"action": "wbgetentities", "ids": qid, "format": "json",
              "props": "claims|labels|sitelinks|descriptions", "languages": "bn|en"}, timeout=30).json()
    return d["entities"][qid]

def labels(ids):
    if not ids: return []
    d = S.get("https://www.wikidata.org/w/api.php", params={"action": "wbgetentities", "ids": "|".join(ids), "format": "json",
              "props": "labels", "languages": "en"}, timeout=30).json()
    return [d["entities"][i]["labels"].get("en", {}).get("value", i) for i in ids]

print("| item IDs | name | Q | P569 date of birth | other dates | instance of | occupation | bn.wikipedia page | description (en) |")
print("|---|---|---|---|---|---|---|---|---|")
for q, ids in qids.items():
    e = wd(q); c = e["claims"]
    def vals(p):
        out = []
        for cl in c.get(p, []):
            dv = cl["mainsnak"].get("datavalue", {}).get("value")
            out.append(dv)
        return out
    dob = [(v["time"], v["precision"]) for v in vals("P569") if isinstance(v, dict) and "time" in v]
    other = {p: [v["time"] for v in vals(p) if isinstance(v, dict) and "time" in v] for p in ("P570", "P1317", "P2031", "P2032")}
    other = {k: v for k, v in other.items() if v}
    inst = labels([v["id"] for v in vals("P31") if isinstance(v, dict)])
    occ = labels([v["id"] for v in vals("P106") if isinstance(v, dict)])
    bn = e.get("sitelinks", {}).get("bnwiki", {}).get("title", "-")
    name = e["labels"].get("bn", {}).get("value", "?")
    print(f"| {ids} | {name} | {q} | {dob or 'NONE'} | {other or '-'} | {inst} | {occ or '-'} | {bn} | {e['descriptions'].get('en',{}).get('value','-')} |")
