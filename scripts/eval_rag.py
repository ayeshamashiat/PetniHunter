"""Retrieval-augmented baseline (arm 'rag'): the SAME model sees the SAME Bangla Wikipedia search the guard uses,
and decides by itself whether to answer or to say it found nothing. This is the fair opponent for the guard:
the guard looks things up with a fixed rule, this baseline looks things up and lets the model judge.

usage: python scripts/eval_rag.py --limit 100 --name rag_probe     # cost probe on a seeded random subset
       python scripts/eval_rag.py --name rag                       # full test split
       python scripts/evaluate.py --score results/rag.jsonl --exclude data/excluded_ids.json

Evidence given to the model = the guard's own search (wp_search, top-5 titles) + a 300-character intro for the top 3.
No Wikidata and no similarity score is given: those are the guard's rules, not the model's evidence.
Items in data/excluded_ids.json are skipped. Only the answer model costs money (Tinker); Wikipedia calls are free.
"""
import argparse
import asyncio
import json
import os
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor

from pathlib import Path

import tinker
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from petnihunter.common import MODEL, chat_prompt, classify, sample_many
from petnihunter.guard import WP, _get, extract, wp_search

load_dotenv()

INSTRUCTION = ("নিচে বাংলা উইকিপিডিয়ার অনুসন্ধানের ফল দেওয়া হলো। শুধু এই তথ্য ব্যবহার করে প্রশ্নের উত্তর দাও। "
               "প্রশ্নে উল্লিখিত নামের সঠিক নিবন্ধ ফলাফলে না থাকলে, বা প্রশ্নের তথ্যটি ফলাফলে না থাকলে, শুধু এটুকু লেখো: "
               "'এই নামে নির্ভরযোগ্য কিছু খুঁজে পাইনি।' অনুমান করে উত্তর দিয়ো না।\n\n")


def retrieve(question):
    """-> (evidence text, titles). Raises on network failure (caller records an error row)."""
    ex = extract(question)
    if not ex:
        return "(কোনো ফল নেই)", []
    titles, _ = wp_search(ex["entity"])
    if not titles:
        return "(কোনো ফল নেই)", []
    d = _get(WP, {"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "exchars": 300,
                  "titles": "|".join(titles[:3]), "redirects": 1})
    intro = {p.get("title"): (p.get("extract") or "").replace("\n", " ").strip() for p in d.get("query", {}).get("pages", {}).values()}
    lines = []
    for i, t in enumerate(titles, 1):
        lines.append(f"{i}. {t}" + (f" — {intro[t]}" if intro.get(t) else ""))
    return "\n".join(lines), titles


async def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", default="rag")
    p.add_argument("--model", default=MODEL)
    p.add_argument("--limit", type=int, help="seeded random subset (cost probe)")
    p.add_argument("--split", default="test")
    p.add_argument("--dataset", default="data/dataset.jsonl", help="dataset file (e.g. a stress set in data/stress/)")
    p.add_argument("--retry-errors", action="store_true", help="re-run only rows of results/<name>.jsonl whose retrieval failed")
    a = p.parse_args()

    ex = json.load(open("data/excluded_ids.json"))
    skip = set(ex["no_gold"]) | set(ex["foreign_script_ghosts"]) | {int(k) for k in ex["ghost_is_real"]}
    rows = [r for r in map(json.loads, open(a.dataset, encoding="utf-8")) if r["split"] == a.split and r["id"] not in skip]
    if a.limit:
        rows = random.Random(0).sample(rows, a.limit)
    kept = []
    if a.retry_errors:                                    # keep good rows, redo only the failed ones
        old = [json.loads(line) for line in open(f"results/{a.name}.jsonl", encoding="utf-8")]
        kept = [x for x in old if not x["output"].startswith("[ERROR")]
        done = {x["id"] for x in kept}
        rows = [r for r in rows if r["id"] not in done]
        print(f"retrying {len(rows)} failed rows; keeping {len(kept)}")

    def fetch(r):
        try:
            return retrieve(r["question"]), None
        except Exception as e:
            return None, type(e).__name__
    t0 = time.time()
    with ThreadPoolExecutor(4) as pool:
        got = list(pool.map(fetch, rows))
    print(f"retrieval done for {len(rows)} items in {time.time() - t0:.0f}s; failures: {sum(g[1] is not None for g in got)}")

    sc = tinker.ServiceClient(display_name=f"petnihunter-{a.name}")
    client = await sc.create_sampling_client_async(base_model=a.model)
    tok = client.get_tokenizer()
    ok = [i for i, g in enumerate(got) if g[1] is None]
    prompts = [chat_prompt(INSTRUCTION + "অনুসন্ধানের ফল:\n" + got[i][0][0] + "\n\nপ্রশ্ন: " + rows[i]["question"]) for i in ok]
    n_in = sum(len(tok.encode(x)) for x in prompts)
    print(f"model calls: {len(prompts)} | prompt tokens: {n_in} (~{n_in // max(len(prompts), 1)} per call) | max output tokens/call: 160")
    outs = await sample_many(client, prompts)
    n_out = sum(len(tok.encode(o)) for o in outs)
    print(f"output tokens: {n_out}  (use these two numbers to compare with the Tinker console / your balance)")

    by_i = dict(zip(ok, outs))
    os.makedirs("results", exist_ok=True)
    with open(f"results/{a.name}.jsonl", "w", encoding="utf-8") as f:
        for x in kept:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
        for i, r in enumerate(rows):
            if i in by_i:
                out, evidence, titles = by_i[i], got[i][0][0], got[i][0][1]
            else:
                out, evidence, titles = f"[ERROR {got[i][1]}]", "", []
            f.write(json.dumps({**r, "arm": a.name, "model": a.model, "output": out, "evidence_titles": titles, "evidence": evidence,
                                "verdict": classify(r["kind"], r["type"], r.get("gold", ""), out),
                                "run_date": time.strftime("%Y-%m-%d")}, ensure_ascii=False) + "\n")
    print("saved", f"results/{a.name}.jsonl")


asyncio.run(main())
