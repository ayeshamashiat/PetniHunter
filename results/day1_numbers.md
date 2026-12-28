# Numbers for the paper (generated 2026-12-14 by notes/make_numbers.py)

Test split only. 'excl.' = 41 items removed via data/excluded_ids.json (6 no-gold items, 34 foreign-script ghosts, 1 ghost that is a real book).

## 1. Provenance

```
73a56f6b70088bd552977cc1526477d812c4cdfcfa0d5a2cf1cd88b362576ab9  data/dataset.jsonl
03f4bd55bdcdfecb1ee89695f7b3d7cd2cd98f989d7ca7693deafe37944bced5  data/raw/ghosts.jsonl
d60b1f7c28d98daac3c17f749853c79e8f2264d36fc62fa9d40910cd789bf251  data/raw/ghosts_recomb.jsonl
930537f793713708264478355b4a4de9eb3f0a631b108e784002eee88a26bf55  data/raw/real.jsonl
```

results/guard_fresh.jsonl: 2367 rows; run dates {'2026-12-10': 2241, '2026-12-14': 126} (first pass 2026-12-10, rows that failed with a network error re-run 2026-12-14). Actions: {'redirect': 313, 'rescue': 1014, 'refuse': 1040}

## 2. Main table, all test items

| system | FAR (ghosts answered) | real correct | real wrong | real not answered | accuracy | coverage | selective risk | F |
|---|---|---|---|---|---|---|---|---|
| C0 plain Qwen3.5-4B | 96.3% [94.9–97.4] (895/929) | 3.7% [2.7–5.0] | 93.4% [91.8–94.7] | 2.9% [2.1–4.0] | 3.7% [2.9–4.6] | 96.8% [95.9–97.4] | 97.9% [97.2–98.5] | 3.8 |
| C1 + 'say if unsure' | 18.2% [15.8–20.8] (169/929) | 1.0% [0.6–1.8] | 19.7% [17.4–22.1] | 79.3% [76.8–81.6] | 37.8% [35.8–40.0] | 19.5% [17.9–21.3] | 97.2% [95.1–98.4] | 1.6 |
| C2 R-Tuning fine-tune | 0.0% [0.0–0.4] (0/929) | 0.0% [0.0–0.3] | 0.0% [0.0–0.3] | 100.0% [99.7–100.0] | 45.6% [43.5–47.8] | 0.0% [0.0–0.2] | n/a (nothing answered) | 0.0 |
| Retrieval-augmented Qwen3.5-4B (same search as the guard) | 3.4% [2.4–4.8] (30/894) | 80.0% [77.5–82.2] | 9.7% [8.1–11.6] | 10.3% [8.7–12.3] | 87.4% [85.9–88.8] | 51.0% [48.8–53.2] | 13.4% [11.5–15.7] | 84.3 |
| PetniHunter (saved run) | 0.1% [0.0–0.6] (1/929) | 86.6% [84.5–88.5] | 1.9% [1.2–2.9] | 11.5% [9.7–13.5] | 92.7% [91.5–93.7] | 48.2% [46.0–50.4] | 2.2% [1.5–3.4] | 91.9 |
| PetniHunter (fresh run, Dec 2026) | 0.1% [0.0–0.6] (1/929) | 86.6% [84.4–88.4] | 2.0% [1.3–3.0] | 11.5% [9.7–13.5] | 92.6% [91.4–93.7] | 48.2% [46.0–50.4] | 2.3% [1.6–3.5] | 91.8 |

## 3. Main table, with exclusions

| system | FAR (ghosts answered) | real correct | real wrong | real not answered | accuracy | coverage | selective risk | F |
|---|---|---|---|---|---|---|---|---|
| C0 plain Qwen3.5-4B | 96.4% [95.0–97.5] (862/894) | 3.7% [2.8–5.0] | 93.4% [91.8–94.7] | 2.9% [2.1–4.1] | 3.7% [2.9–4.6] | 96.8% [95.9–97.5] | 97.9% [97.1–98.4] | 3.8 |
| C1 + 'say if unsure' | 18.0% [15.6–20.7] (161/894) | 1.0% [0.6–1.8] | 19.8% [17.5–22.2] | 79.2% [76.7–81.5] | 37.3% [35.2–39.4] | 19.5% [17.8–21.3] | 97.2% [95.0–98.4] | 1.7 |
| C2 R-Tuning fine-tune | 0.0% [0.0–0.4] (0/894) | 0.0% [0.0–0.3] | 0.0% [0.0–0.3] | 100.0% [99.7–100.0] | 44.8% [42.6–47.0] | 0.0% [0.0–0.2] | n/a (nothing answered) | 0.0 |
| Retrieval-augmented Qwen3.5-4B (same search as the guard) | 3.4% [2.4–4.8] (30/894) | 80.0% [77.5–82.2] | 9.7% [8.1–11.6] | 10.3% [8.7–12.3] | 87.4% [85.9–88.8] | 51.0% [48.8–53.2] | 13.4% [11.5–15.7] | 84.3 |
| PetniHunter (saved run) | 0.1% [0.0–0.6] (1/894) | 87.0% [84.9–88.9] | 1.9% [1.2–2.9] | 11.1% [9.3–13.0] | 92.8% [91.6–93.8] | 49.2% [47.0–51.4] | 2.2% [1.5–3.4] | 92.1 |
| PetniHunter (fresh run, Dec 2026) | 0.1% [0.0–0.6] (1/894) | 86.9% [84.8–88.8] | 2.0% [1.3–3.0] | 11.1% [9.3–13.0] | 92.7% [91.5–93.8] | 49.2% [47.0–51.4] | 2.3% [1.6–3.5] | 92.0 |

## 4. Saved run vs fresh run (Wikipedia/Wikidata are live, so small drift is expected)

11 of 2367 items changed action (0.46%): {('variant', 'refuse', 'redirect'): 4, ('variant', 'refuse', 'rescue'): 1, ('real', 'rescue', 'refuse'): 1, ('variant', 'redirect', 'refuse'): 3, ('real', 'redirect', 'rescue'): 1, ('real', 'redirect', 'refuse'): 1}

## 5. FAR on the ghosts that are actually close to a real title (best similarity >= 0.70)

108 of 894 ghosts (excl.) are that close; the guard answered 1: FAR 0.9% [0.2–5.1]. The other 786 ghosts have no real title within 0.70, so refusing them is trivial.

## 6. Ghost similarity to real titles (circularity check)

```

```

## 7. Why real items are not answered (saved run)

```

```

## 6b. Retrieval baseline: are its 'wrong' answers model errors or source disagreement?

```

```

## 6c. Stress tests: cross-type probes and meaning-preserving changes (data/stress/)

```
/bin/sh: 1: python: not found
```

## 8. Ambiguous questions (same name, different entity, different gold)

```

```

## 9. Scorer audit (flaws in common.py)

```

```

## 10. Missing gold answers (Wikidata)

```

```

## 11. Book gold vs ebanglalibrary catalog

```

```

## 12. Guard ablations (test, exclusions applied, frozen web snapshot; descriptive only)

| variant | what changes | FAR | real correct | real wrong | false rejection | variants handled | wrong-entity answers | errors |
|---|---|---|---|---|---|---|---|---|
| default | nothing (shipped guard) | 0.1% [0.0–0.6] (1/894) | 86.9% [84.8–88.8] | 2.0% [1.3–3.0] | 11.1% [9.3–13.0] | 69.9% [64.7–74.6] | 0 | 0 |
| raw_sim | fold | 0.1% [0.0–0.6] (1/894) | 86.5% [84.3–88.4] | 2.0% [1.3–3.0] | 11.5% [9.8–13.5] | 69.0% [63.8–73.8] | 0 | 0 |
| lev_sim | sim | 0.1% [0.0–0.6] (1/894) | 86.8% [84.6–88.6] | 2.0% [1.3–3.0] | 11.2% [9.5–13.2] | 69.3% [64.1–74.0] | 0 | 0 |
| tri_sim | sim | 0.2% [0.1–0.8] (2/894) | 86.4% [84.3–88.3] | 2.0% [1.3–3.0] | 11.6% [9.8–13.6] | 65.7% [60.4–70.6] | 0 | 0 |
| exact_085 | EXACT=0.85 | 0.1% [0.0–0.6] (1/894) | 86.0% [83.9–88.0] | 2.0% [1.3–3.0] | 12.0% [10.2–14.0] | 70.2% [65.1–74.9] | 0 | 0 |
| exact_088 | EXACT=0.88 | 0.1% [0.0–0.6] (1/894) | 86.7% [84.5–88.6] | 2.0% [1.3–3.0] | 11.3% [9.6–13.3] | 70.2% [65.1–74.9] | 0 | 0 |
| exact_095 | EXACT=0.95 | 0.1% [0.0–0.6] (1/894) | 86.8% [84.6–88.6] | 2.0% [1.3–3.0] | 11.2% [9.5–13.2] | 69.6% [64.4–74.3] | 0 | 0 |
| exact_098 | EXACT=0.98 | 0.1% [0.0–0.6] (1/894) | 86.4% [84.3–88.3] | 2.0% [1.3–3.0] | 11.6% [9.8–13.6] | 68.4% [63.2–73.2] | 0 | 0 |
| near_060 | NEAR=0.6 | 0.1% [0.0–0.6] (1/894) | 86.9% [84.8–88.8] | 2.0% [1.3–3.0] | 11.1% [9.3–13.0] | 69.9% [64.7–74.6] | 0 | 0 |
| near_080 | NEAR=0.8 | 0.1% [0.0–0.6] (1/894) | 86.9% [84.8–88.8] | 2.0% [1.3–3.0] | 11.1% [9.3–13.0] | 69.9% [64.7–74.6] | 0 | 0 |
| top1 | wp_search | 0.0% [0.0–0.4] (0/894) | 78.7% [76.2–81.0] | 2.1% [1.4–3.1] | 19.2% [17.0–21.7] | 67.2% [61.9–72.0] | 0 | 0 |
| top3 | wp_search | 0.0% [0.0–0.4] (0/894) | 85.6% [83.4–87.5] | 2.4% [1.7–3.5] | 12.0% [10.2–14.0] | 69.3% [64.1–74.0] | 0 | 0 |
| no_type_check | is_type | 0.1% [0.0–0.6] (1/894) | 85.2% [83.0–87.2] | 1.9% [1.2–2.9] | 12.9% [11.0–15.0] | 65.0% [59.7–70.0] | 0 | 0 |
| no_suggestion | wp_search | 0.1% [0.0–0.6] (1/894) | 86.9% [84.8–88.8] | 2.0% [1.3–3.0] | 11.1% [9.3–13.0] | 9.4% [6.7–13.1] | 0 | 0 |

