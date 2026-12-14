# Status of the paper's 11 `\todo{}`s (14 Dec 2026)

The LaTeX draft (`main.tex`) is **not on this machine**; paste numbers from `results/day1_numbers.md`.

| # | TODO in the draft | Status | Evidence / what is left |
|---|---|---|---|
| 1 | verify the intro example (Dhusor Nodir Opare) is in `results/c0.jsonl` | **you** (5 min) | `grep` the title in `results/c0.jsonl`; if absent, pick an example that is. |
| 2 | decide on the 6 no-gold items | **done** | all 5 entities have no P569 on Wikidata (`notes/gold_check.py`). Excluded via `data/excluded_ids.json`; report both ways. |
| 3 | LLM-as-judge baseline | **done as a retrieval-augmented baseline instead** | `results/rag.jsonl` (full test, 0 errors, ~$0.25). FAR 3.4% vs guard 0.1%; but 35 of 37 wrong writer answers repeat what Wikipedia says (Wikipedia vs Wikidata disagreement). LLM-as-judge itself not run. |
| 4 | agreement between human audit and automatic scorer | **you** | `audit/output_audit.md` is still unfilled. 100 items. A first piece already exists: `notes/scorer_audit.py` shows the lenient scorer accepts 28 wrong book/film answers for C0. |
| 5 | replace Table 2 with a fresh run + access date | **done** | `results/guard_fresh.jsonl`: first pass 10 Dec 2026, 126 network-failed rows re-run 14 Dec. 0 errors. 99.5% of actions identical to the saved run. |
| 6 | why 127 real entities go unanswered, with an example | **done** | `notes/film_failures.py`. 122 unanswered after excluding no-gold. Films: 43 homonym, 20 wrong-type page, 17 not found, 4 did-you-mean. |
| 7 | outside test that does not share the ghost filter | **partly** | circularity measured (`notes/ghost_similarity.py`): 88.6% of ghosts have no real title within 0.70. FAR on the 108 ghosts within 0.70 of a real title (fresh run, exclusions applied): 1/108, 0.9% [0.2-5.1]. A truly outside test still needs new ghosts (see recommendation). |
| 8 | error categories from 20-30 failures | **done (automatic)** | same table as #6; read 20-30 by hand to confirm. |
| 9 | fill in `ghost_names_check.md` | **you** | human judgement on 50 names. |
| 10 | data and code licence | **you** | catalog is CC-BY-NC-4.0 (if used); decide your own code/data licence. |
| 11 | AI-use disclosure | **you** | factual draft in `notes/ai_use_disclosure_draft.md`; edit and own it. |
