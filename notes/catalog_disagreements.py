"""Look up the 6 catalog-vs-Wikidata book disagreements on Wikidata. Run: PYTHONPATH=. python notes/catalog_disagreements.py"""
import json, os, requests, unicodedata
from dotenv import load_dotenv
from petnihunter.common import fold
load_dotenv()
S = requests.Session(); S.headers["User-Agent"] = os.environ.get("PETNIHUNTER_UA", "PetniHunter/0.1 (research prototype)")
W = "https://www.wikidata.org/w/api.php"
rows = {r["id"]: r for r in map(json.loads, open("data/dataset.jsonl", encoding="utf-8"))}
a, b = "শীর্ষেন্দু মুখোপাধ্যায়", "শীর্ষেন্দু মুখােপাধ্যায়"
print("2741: fold equal:", fold(a) == fold(b), "| NFC equal:", unicodedata.normalize("NFC", a) == unicodedata.normalize("NFC", b))
print("   gold  :", [hex(ord(c)) for c in a[-12:-6]]); print("   catalog:", [hex(ord(c)) for c in b[-12:-6]])
for i in (2790, 2805, 2807, 2812, 2925):
    r = rows[i]; q = r["qid"]
    e = S.get(W, params={"action": "wbgetentities", "ids": q, "format": "json", "props": "claims|labels|descriptions|sitelinks", "languages": "bn|en"}, timeout=30).json()["entities"][q]
    auth = [c["mainsnak"]["datavalue"]["value"]["id"] for c in e["claims"].get("P50", []) if "datavalue" in c["mainsnak"]]
    lab = S.get(W, params={"action": "wbgetentities", "ids": "|".join(auth), "format": "json", "props": "labels", "languages": "en|bn"}, timeout=30).json()["entities"] if auth else {}
    print(i, r["bn"], q, "| en label:", e["labels"].get("en", {}).get("value"), "| desc:", e["descriptions"].get("en", {}).get("value"),
          "| P50:", [lab[x]["labels"].get("en", {}).get("value") for x in auth], "| bnwiki:", e.get("sitelinks", {}).get("bnwiki", {}).get("title"))
