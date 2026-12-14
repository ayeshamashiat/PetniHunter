# Dataset split (frozen)

> **DRAFT written by Claude from verified computations (14 Dec 2026). Ayesha: rewrite this in your own words and re-check each number with the command shown before it goes in the paper.**

## What is frozen
`data/dataset.jsonl` (4,794 rows). `sha256` starts `73a56f6b`. All hashes are in `data/SPLIT_SHA256.txt`.
It rebuilds byte-for-byte from `data/raw/*.jsonl` with `scripts/build_dataset.py` (`random.seed(11)`).
Check: rebuild into an empty folder, then `cmp` the two files. (Verified 9 Dec and again 14 Dec.)

**Rule: tune on train only. The test set is used for final numbers.** Raw data and `dataset.jsonl` are never edited; problems are handled by an exclusion list.

## Design
- **Train (2,427)**: real writers 1,097, real books 325; ghost writers 663, ghost books 342 (650 invented + 355 spliced).
- **Test (2,367)**: real writers 469, books 139, films 500; ghosts writers 283, books 146, films 500 (626 invented + 303 spliced); variants (misspelled real names) writers 200, books 130.
- **Films are a held-out type** (none in train). **Phrasing B is held out** (none in train). **Variants appear only in test.**
- Real test items are split in popularity terciles by Wikidata sitelink count: famous 384, mid 348, obscure 376.

## Leakage checks (computed 14 Dec 2026)
| check | result |
|---|---|
| Wikidata IDs shared by train and test | **0** |
| exact real names shared by train and test (any type) | 23 (9 within the same type): different entities with the same name (homonyms) |
| ghost names shared by train and test | 1 (`রবীন্দ্রনাথ সেন`, writer); matters only for C2 |
| ghost names equal to a real name | 0 |

> The earlier handoff said 25 real-name overlaps; the current count is 23. Re-run before quoting.

## Known data-quality issues (found Dec 2026; handled by exclusion, not by editing)
`data/excluded_ids.json`, produced by `scripts/make_exclusions.py`. Evaluate with `--exclude data/excluded_ids.json`. Report both with and without.

| issue | test | train | what happened |
|---|---|---|---|
| no gold answer | 6 | 16 | real writers with no date of birth (P569) on Wikidata, so "correct" is undefined. Checked on wikidata.org for all 5 test entities (IDs 248/249 are one entity and its misspelling): real Bengali writers with Bangla Wikipedia pages, no birth date; two have a death date only. |
| foreign-script ghost names | 34 (9 book, 17 film, 8 writer) | 33 | the ghost generator (Qwen) sometimes emitted Chinese, Korean, Cyrillic, etc. letters, e.g. `u床অনল`; trivially spotted by script. |
| a "ghost" that is a real book | 1 (id 3330) | 0 | `অন্ধকারের গল্প`, found via the ebanglalibrary catalog. The guard refused it, so the guard was right and the label wrong. |

A hand-edit of 26 ghost names on 8 Dec changed the shuffle and broke the hash. It was reverted (commit `14a69c2`). The edited names were never validated against Wikipedia, so some may be real people.

## Ambiguity in the benchmark (not excluded; reported)
9 film names are shared by 2-3 different real films, covering 21 test items (1.9% of real, 4.2% of films), each with a different gold director. `notes/ambiguous_questions.py`. Asking "which one?" is the correct behaviour for these.

## One design change after seeing test data
Redirect candidates were not type-checked. After a demo failure the guard was fixed once. Misspelling handling went from 65.2% to 70.0%; nothing else changed. Both runs are saved (`results/guard_v1.jsonl`, `results/guard.jsonl`). A third run (`results/guard_fresh.jsonl`, 10/14 Dec 2026) agrees on 99.5% of items.

## Open
- Whether to also report results with the 6 + 34 + 1 items excluded as the main table (recommended: report both).
