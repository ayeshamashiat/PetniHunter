"""Write data/excluded_ids.json: dataset items that cannot be scored or whose label is unreliable.

The frozen dataset is never edited (see data/SPLIT_SHA256.txt). Instead these IDs are excluded at
scoring time, and results are reported both with and without them.

  no_gold               real/variant items whose gold answer is empty (cannot be marked correct)
  foreign_script_ghosts ghosts whose name contains non-Bengali letters (generator glitch; trivially spotted)
  ghost_is_real         ghosts later found to be real entities (checked against the ebanglalibrary catalog)
"""
import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NON_BENGALI = re.compile(r"[^ঀ-৿\s\-'.()০-৯0-9]")  # anything but Bengali, space, basic punctuation, digits
GHOST_IS_REAL = {3330: "অন্ধকারের গল্প is a real book by তৌফির হাসান উর রাকিব (ebanglalibrary catalog)"}

rows = [json.loads(line) for line in open(ROOT / "data" / "dataset.jsonl", encoding="utf-8")]
by_id = {r["id"]: r for r in rows}

out = {
    "no_gold": sorted(r["id"] for r in rows if r["kind"] != "ghost" and not (r.get("gold") or "").strip()),
    "foreign_script_ghosts": sorted(r["id"] for r in rows if r["kind"] == "ghost" and NON_BENGALI.search(r["bn"])),
    "ghost_is_real": {str(i): why for i, why in GHOST_IS_REAL.items()},
}
assert all(by_id[i]["kind"] == "ghost" for i in GHOST_IS_REAL), "ghost_is_real must be ghost items"

(ROOT / "data" / "excluded_ids.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

for key in ("no_gold", "foreign_script_ghosts"):
    c = collections.Counter((by_id[i]["split"], by_id[i]["kind"], by_id[i]["type"]) for i in out[key])
    print(f"{key}: {len(out[key])}")
    for k, v in sorted(c.items()):
        print("   ", k, v)
print("ghost_is_real:", list(out["ghost_is_real"]))
