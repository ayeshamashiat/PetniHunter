# Claims ledger

Every number that may appear in the paper, where it comes from, how to regenerate it, and what must be said next to it.
**Rule: if a number is not in this file, do not put it in the paper. If a caveat is listed, the sentence must carry it.**
Regenerate everything with `PYTHONPATH=. python notes/make_numbers.py` and `python scripts/make_paper_assets.py` (both read `results/*.jsonl`).
Test split, 2,367 items; "excl." = the 41 items in `data/excluded_ids.json` removed (6 with no gold answer, 34 ghosts with corrupt names, 1 ghost that is a real book). Report both.

## 1. Data
| Claim | Number | Source | Caveat |
|---|---|---|---|
| Dataset is frozen | 4,794 rows, sha256 starts `73a56f6b` | `data/SPLIT_SHA256.txt` | rebuilds byte-for-byte from `data/raw` (checked 9, 14 Dec) |
| Test set size | 2,367 (real 1,108 / ghosts 929 / variants 330) | `data/dataset.jsonl` | films and phrasing B are not in train |
| No train/test entity overlap | 0 shared Wikidata IDs | computed 14 Dec | 23 exact real names are shared (different entities); 1 ghost name is shared |
| Data-quality exclusions | 41 test items | `data/excluded_ids.json` | the 34 corrupt ghost names came from the Qwen name generator |

## 2. Baselines (test, excl. in brackets where it differs)
| Claim | Number | Source | Caveat |
|---|---|---|---|
| Plain Qwen3.5-4B answers invented names | 895/929 = 96.3% (excl. 862/894 = 96.4%) | `results/c0.jsonl` | counts a refusal only if `is_abstain` fires; if the loose pattern `কোনো…নেই` is not counted as a refusal, 97.7% |
| Plain Qwen real-correct | 3.7% (41/1,103 excl.) | same | the scorer is lenient for books/films: a strict scorer gives **1.2% (13)**; 28 "correct" answers shared only a surname with the gold. The strict number makes the baseline look worse, not better |
| "Say if unsure" prompt | FAR 18.0% (161/894), real correct 1.0%, 79.2% of real questions not answered | `results/c1.jsonl` | the prompt cuts ghost answers but also refuses nearly everything real |
| Refusal fine-tune (C2) | answers nothing: FAR 0/894, real correct 0, 100% not answered | `results/c2.jsonl` | **cause:** the base model got only 35 of 1,422 real training questions right (46 abstained, 1,341 wrong), so almost every refusal target was a true "don't know"; the 35 is an upper bound (lenient scorer) |
| Retrieval-augmented Qwen3.5-4B (same search as the guard) | FAR 3.4% (30/894), real correct 80.0%, real wrong 9.7%, selective risk 13.4%, misspellings handled 6.4% | `results/rag.jsonl`, 2,326 items, 0 errors, run 14-15 Dec, about $0.26 | see 3 and 4; **do not present as "the model is wrong 9.7% of the time"** |
| Most of the retrieval baseline's wrong writer answers repeat Wikipedia | 35 of 37 wrong writer answers give a year that is in the Wikipedia text it was shown | `notes/rag_wrong_analysis.py` | writers only; films (58 wrong) and books (12) are not analysed |

## 3. The guard (fresh live run 10 Dec, 126 failed lookups re-run 14 Dec; 0 errors)
| Claim | Number | Source | Caveat |
|---|---|---|---|
| Invented names answered | 1/894 = 0.1% [0.0-0.6] (all items 1/929) | `results/guard_fresh.jsonl` | **most ghosts are easy**: 88.6% have no real title within 0.70 similarity. On the 108 ghosts within 0.70: 1/108 = 0.9% [0.2-5.1] |
| Real correct | 86.9% [84.8-88.8] (all items 86.6%) | same | "correct" = agrees with the Wikidata value, and the guard answers from Wikidata: partly agreement with its own source (see 5) |
| Real wrong | 2.0% | same | |
| Real not answered | 11.1% | same | **mostly correct caution:** of 122 unanswered, films are 84: 43 ask "which one?" for same-titled films, 20 find a page of the wrong kind, 17 not found, 4 did-you-mean (`notes/film_failures.py`, saved run) |
| Selective risk | 2.3% (23/980 answered) | same | |
| Misspelled names handled | 69.9% [64.7-74.6], 0 answered about the wrong entity | same | "handled" counts "did you mean X?" to the right X |
| Fresh run agrees with the earlier run | 11 of 2,367 actions differ (0.46%) | `results/day1_numbers.md` s.4 | Wikipedia and Wikidata are live |
| Latency | about 1.7 s per item per worker | `--limit` smoke tests | network bound; not a benchmark |

## 4. What the guard's parts do (ablations; test, excl., frozen web snapshot; `results/ablations.md`)
| Claim | Number | Caveat |
|---|---|---|
| Spelling folding `fold()` makes no measurable difference here | real correct 86.9% vs 86.5% without it; misspellings handled 69.9% vs 69.0% | moves 8 of 329 misspellings from "did you mean" to a direct answer. **Do not call `fold()` a contribution.** |
| Spelling robustness comes from the search engine's own "did you mean" | misspellings handled 69.9% -> 9.4% without it | the guard borrows this from Bangla Wikipedia's search |
| Thresholds barely matter | match threshold 0.85-0.98: real correct 86.0-86.8%, FAR unchanged; confirm threshold 0.60/0.80: identical to default | descriptive only on test; nothing was tuned on it |
| Search depth matters | top-1 78.7%, top-3 85.6%, top-5 86.9% real correct | films with several same-titled pages |
| Type check matters a little | without it: real correct 85.2%, misspellings handled 65.0% | FAR unchanged |
| Safety does not depend on any setting | FAR is 0 or 1 ghost under every variant (2 for trigram similarity) | **because the ghosts are easy**, not because the design is proven |

## 5. Validity threats (state them)
- **Gold = Wikidata, and so is the guard's answer.** The retrieval baseline's "wrong" answers mostly copy Bangla Wikipedia, which disagrees with Wikidata (e.g. one writer: Wikipedia 1902, gold 1906). Real-correct measures agreement with Wikidata, not truth. Ghost-refusal numbers do not have this problem.
- **Wikidata errors exist.** 1 of the 75 test books also in the ebanglalibrary catalogue has a wrong Wikidata author (`পদ্মা নদীর মাঝি`). The guard repeats it and is scored correct. 3 other disagreements are same-titled different works.
- **Benchmark ambiguity.** 9 film names cover 21 test items (1.9% of real) with different gold directors for identical question text.
- **Ghost construction.** Original ghosts were kept only if no top-3 Wikipedia title was >=0.85 similar (raw similarity, no folding), while the guard answers at >=0.92 on folded similarity over the top 5: the guard's low FAR is largely true by construction for those ghosts. Below 0.92 similarity the guard can never answer, by design.
- **Typo versus different person.** A name within 0.92 of a real name is treated as a misspelling and answered with a disclosure. The guard cannot tell a typo from a near-duplicate invented name: 24 of 34 such names were answered (section 6).
- **Single answer model, three question types, Bangla literary entities.** Say so.
- **Language-model extractor.** Only the two template phrasings per type are matched by regex. Anything else (e.g. curly quotes) is read by Qwen via Tinker. "The guard never calls a language model" holds only for exact template questions.
- **Human audit not done yet.** `audit/output_audit.md` is empty; the automatic scorer's agreement with a human is unmeasured.

## 6. Stress tests (`data/stress/`, seeded, hashes in `data/stress/SHA256.txt`)
| Claim | Number | Source |
|---|---|---|
| Entity asked as the wrong kind | answered 0/160 | `results/stress_s1_cross_type.jsonl` |
| Same behaviour after meaning-preserving changes | extra spaces 50/50, decomposed Unicode 50/50, curly quotes 50/50 (handled by the LLM extractor), invisible joiner 45/50 | `results/stress_s3_metamorphic.jsonl` |
| Outside ghost test (334 invented writer names built from an independent source, `scripts/make_outside_ghosts.py`), by similarity to the closest real Wikipedia title | below 0.70: answered 0/100 (98 refused, 2 "did you mean"); 0.70-0.85: 0/100 (53 refused, 47 asked); 0.85-0.92: 0/100 (25 refused, 75 asked); **0.92-0.99: 24/34 answered = 71% [54-83]** (10 refused), each with a disclosure "I read X as Y" | `results/stress_s2_outside_ghosts.jsonl`, `paper/figures/fig_bands.pdf` |
| What that means | Below 0.92 the guard cannot answer by design, so 0% there is a property of the rule, not evidence of robustness. The real finding is the near-duplicate band: the guard cannot tell a misspelling from a different person, and answers about the near-duplicate with a disclosure. | |
| Same outside ghosts, retrieval-augmented Qwen3.5-4B (`results/stress_s2_rag.jsonl`, 334 items, 0 errors, about $0.04) | answered by band: below 0.70: 2/100; 0.70-0.85: 6/100; 0.85-0.92: 21/100; 0.92-0.99: 17/34 (50%). Below 0.92 it answered 29 of 300 (9.7%) where the guard answered 0. | Reading the 29 by hand (an informal count, not yet audited by you): 23 substituted a different real person with no disclosure (e.g. `নেভিল সরকার` answered as Neville Chamberlain); 5 repeated the asked name exactly (probably real people, i.e. mislabelled ghosts); 1 was a refusal the detector missed. So the baseline's rate is slightly overstated, and the guard's 0 below 0.92 is by design. The fair comparison point: the guard discloses what it assumed; the baseline does not. |
| Caveats for the outside ghosts | (1) Writers only; books and films not tested. (2) "Ghost" means: no top-5 Bangla Wikipedia title >=0.99 similar and no near-exact Wikidata search hit. The Wikidata search matches labels almost exactly, so it is a weak check; a real person with that name who is on neither site cannot be ruled out. (3) Several names in the 0.92-0.99 band look like plausible real people (e.g. common Bengali names), so that band measures behaviour on near-duplicate names, not a clean hallucination rate. Do not call 71% a "false acceptance rate" without these words. (4) Only 34 items fall in the top band (real collisions are rare in random recombination). | |

## 7. Do NOT claim
- "The guard is more accurate than an LLM" without the Wikidata-agreement caveat.
- "`fold()` improves Bangla spelling robustness".
- "FAR 0.1%" without saying most ghosts are easy and giving the hard-subset number.
- "No LLM involved" without the extractor caveat.
- Any number about the human audit, the ghost-name naturalness check, or student status: not done.
- Anything about models other than Qwen3.5-4B: not run.

## 8. Still yours to do (not done by Claude)
1. `audit/output_audit.md` (100 items) and the agreement with the scorer.
2. `audit/ghost_names_check.md` (50 names).
3. Data and code licence; the catalogue is CC-BY-NC-4.0 if cited.
4. AI-use disclosure wording (draft facts in `notes/ai_use_disclosure_draft.md`), in the paper and on the submission form.
5. Rewrite every section in your own words; check every citation against the real paper.
6. Student-status letter, OpenReview submission, anonymised repo or no repo link.
