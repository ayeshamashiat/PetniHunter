# Status of the paper's 11 `\todo{}`s (updated 16 Dec 2026)

The LaTeX draft (`main.tex`) is **not on this machine**. Paste from `paper/tables.tex` (LaTeX tables, generated), `paper/figures/` (PDF figures) and check every sentence against `paper/claims_ledger.md`.

| # | TODO in the draft | Status | Evidence / what is left |
|---|---|---|---|
| 1 | verify the intro example (Dhusor Nodir Opare) is in `results/c0.jsonl` | **you** (5 min) | `grep` the title in `results/c0.jsonl`; if absent, pick an example that is. |
| 2 | decide on the 6 no-gold items | **done** | all 5 entities have no P569 on Wikidata (`notes/gold_check.py`). Excluded via `data/excluded_ids.json`; report both ways. |
| 3 | LLM-as-judge baseline | **done as a retrieval-augmented baseline instead** | `results/rag.jsonl` (full test, 0 errors, about $0.26). FAR 3.4% vs guard 0.1%; but 35 of 37 wrong writer answers repeat what Wikipedia says. LLM-as-judge itself not run. |
| 4 | agreement between human audit and automatic scorer | **you** | `audit/output_audit.md` still unfilled (100 items). Already measured without a human: the lenient scorer accepts 28 wrong book/film answers for C0 (`notes/scorer_audit.py`). |
| 5 | replace Table 2 with a fresh run + access date | **done** | `results/guard_fresh.jsonl`: first pass 10 Dec 2026, 126 network-failed rows re-run 14 Dec; table in `paper/tables.tex` (`tab:main`). |
| 6 | why 127 real entities go unanswered, with an example | **done** | `notes/film_failures.py`: 122 unanswered after exclusions; films: 43 homonym, 20 wrong-type page, 17 not found, 4 did-you-mean. |
| 7 | outside test that does not share the ghost filter | **done (writers only)** | 334 invented writer names from an independent source (`scripts/make_outside_ghosts.py`), 4 similarity bands; `results/stress_s2_outside_ghosts.jsonl`, `paper/figures/fig_bands.pdf`, `tab:stress`. Result: 0/300 answered below 0.92 (true by design); 24/34 (71%) answered with disclosure in the 0.92-0.99 band. Caveats in `paper/claims_ledger.md` s.6. Books/films not tested. |
| 8 | error categories from 20-30 failures | **done (automatic)** | same table as #6; read 20-30 by hand to confirm. |
| 9 | fill in `ghost_names_check.md` | **you** | human judgement on 50 names. |
| 10 | data and code licence | **you** | catalogue is CC-BY-NC-4.0 (if cited); decide your own code/data licence. |
| 11 | AI-use disclosure | **you** | factual draft in `notes/ai_use_disclosure_draft.md`; edit and own it. |

## New since the original list
- Guard ablations (`results/ablations.md`, `tab:ablation`): `fold()` does not matter; the search engine's spelling suggestion does.
- Stress tests (`data/stress/`, `tab:stress`): 0/160 cross-type answers; 90% consistency under invisible characters; curly quotes only work through the LLM extractor.
- Figures: `paper/figures/fig_main.pdf`, `fig_bands.pdf` (both done).
- Claims ledger: `paper/claims_ledger.md`.
