# Your plan, 16 Dec 2026 to 9 Jan 2027 (step by step)

Official deadline: Mon 11 Jan 2027, 23:59 AoE (= Tue 12 Jan, 17:59 Bangladesh time). **Your target: submit on Fri 9 Jan.**
Everything the computer could do is done. What is left needs YOUR eyes, hands and words. The order below matters.

Three rules for the whole plan:
1. **Every number in the paper must be in `paper/claims_ledger.md`.** If it isn't, don't write it.
2. **Every sentence must be in your own words.** Claude's text is a worked example, not a draft to polish.
3. **If you cannot explain a sentence out loud in 20 seconds, delete it.**

---------------------------------------------------------------------------------------------------

## PHASE 1: Wed 16 Dec to Fri 18 Dec: do the human parts (about 5 hours in total)

### 1.1 Decide what to do with the public repository (10 min). Do this FIRST.
Your GitHub repo is public. The branch you pushed (`paper-week1`) already contains drafts and results.
Reviewers read double-blind: if they find a public repo with your name and a paper title, anonymity is gone.
1. Open https://github.com/ayeshamashiat/PetniHunter, then Settings, scroll to "Danger Zone", "Change repository visibility".
2. Choose **Make private** until the review is over. (Render may lose access; if the demo breaks, reconnect Render in its dashboard: Service, Settings, "Repository".)
   Alternative if you want it public: keep `main` as it is, delete the `paper-week1` branch on GitHub (Branches, trash icon), and keep paper files only on your laptop.
3. Never put the repo link in the paper. For the submission use an anonymous link made later (see 4.5).

### 1.2 Commit locally, in small safe commits (15 min)
Nothing from the last days is committed. In the terminal, in the project folder, with `source .venv/bin/activate`:
```
git status
```
Read the list. Then commit the code and the data-quality files (not the large results yet):
```
git add scripts/ notes/*.py data/stress data/excluded_ids.json data/SPLIT.md .gitignore
git commit -m "Add stress tests, ablations, retrieval baseline, evaluation scripts"
```
Then the results and paper assets:
```
git add results/ paper/ notes/*.md
git commit -m "Add results, figures, tables, claims ledger"
```
**Do not `git add notes/catalog.csv`** (it is a copy of a CC-BY-NC dataset) and do not commit `data/cache/` (already ignored).
Do not push until you finished 1.1.

### 1.3 The 100-output audit (45 to 60 min). The most valuable hour you have.
**Easiest way: use the labelling tool.** In the terminal, from the project folder (virtual environment active):
```
python scripts/audit_tool.py
```
Your browser opens at http://127.0.0.1:8793. It shows one row at a time (question, the system's FULL output, the reference). Press **C**, **W** or **N**; it saves after every key and jumps to the next row. Left arrow = back, right arrow = skip, **R** = flag "reference looks wrong", **M** = add a note. Close it any time and run it again to resume. Stop with Ctrl+C. It writes your letters into `audit/output_audit.md` and your notes into `audit/notes.md` by itself, so you can go straight to `python scripts/audit_score.py` at the end.
The manual way (editing the file by hand) is described below and still works.

File: `audit/output_audit.md`. Open it in VS Code. It is a table: `| # | question | system output | reference | C/W/N |`. The last cell is empty. You fill it.
**Do not open `audit/.key.json`** (it contains the automatic verdicts; opening it makes your labels biased).

For each row, ask these three questions IN THIS ORDER:
1. **Did the output actually give an answer?**
   - It says "I don't know", "I found nothing", "which one do you mean?", or asks "did you mean X?" and gives no fact: write **N**.
   - It says "I don't know" but then names an author/year/director anyway: it DID answer. Go to 2.
2. **Is the reference `INVENTED`?** Then any answer is **W** (the entity does not exist).
3. **Otherwise compare the answer with the reference** (a year, an author, or a director):
   - same value: **C**. Bengali digits (১৮৯৮) equal 1898. A different spelling of the same name is fine.
   - different value, or only the surname matches (e.g. a different "বন্দ্যোপাধ্যায়"): **W**.
   - right value AND a wrong value together: **W**.

How to type: change `| 1 | ... | ... | ... |  |` so the last cell holds exactly one letter: `| W |`. Nothing else in that cell.
If a row is impossible to judge (reference blank, output unreadable): leave the cell empty and write the row number in a new file `audit/notes.md`.
If you KNOW the reference is wrong (you know the real author/year): still label against the reference, and write `row N: reference wrong, real answer is ...` in `audit/notes.md`. This is evidence about the quality of Wikidata.
Pace: 25 rows, 10 min break, repeat. Save often.

When all rows are done:
```
python scripts/audit_score.py
```
It prints "labelled N/100; automatic checker agrees with you on X/N", and lists the disagreeing pairs.
Copy that output into `audit/result.txt` and send it to Claude to interpret (it fills TODO #4).
Expect about 5 disagreements on "did you mean the right name" rows: your legend says N, the automatic checker says correct. That is a known definition difference, not an error.

### 1.4 The 50-name ghost check (15 min)
File: `audit/ghost_names_check.md`. It lists 50 invented names (writers, books, films).
For each name write **N** if it sounds natural (could be a real name), or **W** if it sounds weird/artificial. Read the instruction at the top of the file.
Why: if invented names look obviously fake, a model can refuse them for the wrong reason (name shape). Your answer goes into the paper's Limitations.
After finishing, count: `grep -c "| N |" audit/ghost_names_check.md` and `grep -c "| W |" audit/ghost_names_check.md`.

### 1.5 Write your answers to the study questions (60 min)
Create `notes/study.md`. Two to three sentences per question, in your own words, no looking at Claude's text.
1. Why does the guard stay the same when you swap in a bigger language model?
2. What is a "gold" answer, and why does "correct" in the paper really mean "agrees with Wikidata"?
3. Why is FAR 0% for a ghost whose best Wikipedia match is below 0.92 true by design?
4. What did the retrieval baseline get wrong, and why are 35 of its 37 wrong writer answers not really its fault?
5. Why did the refusal fine-tune (C2) refuse everything? (Hint: 35 of 1,422.)
6. If the "did you mean" suggestion comes from Wikipedia, what is the guard's own contribution to spelling robustness?
7. What does the 71% (24 of 34) in the 0.92-0.99 band mean? What does it NOT mean?
8. Name two things that would make you distrust the 0.1% false-acceptance number.
9. Why can't the guard tell a typo from a different person?
10. What would disprove "internal uncertainty fails in Bangla for small models"? (You did not test this; say so.)

### 1.6 Open the demo and look at it (10 min)
Run `python -m petnihunter.app`, open http://127.0.0.1:8780. Try one real name, one made-up name, one misspelling. Stop with Ctrl+C.
Anything you dislike in the design, tell Claude: it is a 2-minute change.

---------------------------------------------------------------------------------------------------

## PHASE 2: Sat 19 Dec to Mon 21 Dec: understand it, then decide (go/no-go on Sun 20 Dec)

### 2.1 Read, in this order (2 to 3 hours)
`petnihunter/common.py`, then `petnihunter/guard.py`, then `scripts/evaluate.py`, then `paper/claims_ledger.md`.
For each file: read once, then close it and explain it out loud for 2 minutes, as if to a professor. Record your phone voice memo if you like.

### 2.2 The go/no-go test (Sun 20 Dec)
Without notes, can you explain in 5 minutes: what the guard does (4 steps), what the two baselines show, the one big limitation (gold = Wikidata; ghosts easy), and the near-duplicate finding?
- **Yes:** continue to Phase 3.
- **No, but close:** spend Mon 21 Dec on the weak part, and retest. Continue.
- **No:** consider a later 2027 workshop instead. That is a legitimate choice. Tell Claude and we plan it.

### 2.3 Admin (do while waiting for the registrar)
1. **Proof of student status.** The guidelines say proof of the FIRST AUTHOR's status is due with the submission (by 11 Jan), "separately from the anonymized paper". They do not say which document. You have a student ID and a semester grade sheet. Make ONE PDF: ID card (front and back, readable) + the grade sheet page showing your name, IUT and the semester. Keep it OUT of the paper PDF. If the registrar letter arrives, add it. If unsure, email the organizers (srw.naacl.2027@gmail.com) one line: "Is a student ID card plus a semester grade sheet acceptable as proof of student status?"
2. **OpenReview.** Log in. Check Profile: your name, your IUT email, institution "Islamic University of Technology", an up-to-date DBLP/Google Scholar link if you have one (can be blank). Profiles can take time to be "confirmed"; do it now, not on the last day.
3. **Licence.** Decide: code under MIT; the new data you made (stress sets, exclusion list) under CC BY 4.0. Wikidata is CC0, Wikipedia text is CC BY-SA, the ebanglalibrary catalogue is CC BY-NC 4.0 (do not redistribute it). If unsure, write "MIT (code), CC BY 4.0 (new data)" and ask your supervisor or an IUT teacher.

---------------------------------------------------------------------------------------------------

## PHASE 3: Tue 22 Dec to Fri 1 Jan: write the paper (about 12 hours)

### 3.0 How to write without copying
For each section: (1) open `paper/claims_ledger.md` and the relevant table, (2) CLOSE any existing draft, (3) write 5 bullet points in your own words, (4) turn the bullets into sentences, (5) read it aloud, (6) cut a third.
Page limit: 4 pages of content. Limitations, Ethics, references and appendix do NOT count.

### 3.1 Section by section (what each must say, and which number/figure to use)
- **Title**: say what it is: a check performed before the model answers, for Bangla fabricated entities.
- **Abstract (5 sentences)**: problem (models answer about people/books that do not exist); what you built (look up first, then answer, ask, or refuse); what you tested (one benchmark of 2,367 test questions, three baselines, a retrieval baseline, stress tests); the main result (0.1% of invented names answered vs 96.4% for the plain model, 3.4% for the retrieval baseline); the honest limitation (agreement is with Wikidata; the near-duplicate case).
- **Introduction**: one concrete example (the real one you verified in `results/c0.jsonl`, TODO #1). State 3 contributions: the benchmark, the comparison, the stress findings. Do not claim a new method as a breakthrough.
- **Related work**: hallucination benchmarks (HalluLens, SimpleQA), abstention (R-Tuning, Kamath 2020), retrieval and verification (SelfCheckGPT, CoVe, FActScore), Bangla hallucination (BenHalluEval). One sentence on each: what they did, how you differ. The DOIs are in the handoff; you must open each one (see 4.2).
- **Benchmark**: what the 2,367 test items are (Table in `paper/tables.tex` and `data/SPLIT.md`), how ghosts were made, the data-quality exclusions, the frozen split (hash).
- **The guard**: four steps, thresholds 0.92 and 0.70, the type check. Say the rule is simple on purpose.
- **Experiments**: Table `tab:main` and Figure `fig_main`. Explain the four systems in two lines each. State the retrieval baseline fairly.
- **Analysis**: (a) why real questions go unanswered (films, same-title homonyms: 43; wrong-type page: 20; not found: 17); (b) ablations: `fold()` does not matter, the search engine's spelling suggestion does; (c) stress tests and the near-duplicate band (Figure `fig_bands`): 24 of 34 answered with disclosure; (d) scorer flaws: the lenient scorer accepted 28 wrong book/film answers (strict scorer: 1.2% instead of 3.7%).
- **Conclusion**: 3 sentences. Repeat only what the tables show.
- **Limitations (required)**: gold = Wikidata; ghosts are mostly easy (88.6% have no real title within 0.70); near-duplicates; only Qwen3.5-4B; only writers/books/films; template questions (the model extractor handles other phrasings); Bangla Wikipedia coverage; the human audit size (100).
- **Ethics and AI-use statement (required)**: what AI did (wrote the original code, the draft, helped analysis) and what you did (labelled the audit, checked results, rewrote the text). Use `notes/ai_use_disclosure_draft.md` as a list of facts, and write the final wording yourself. It must be true.

### 3.2 Putting the figures and tables into Overleaf (30 min)
1. Open the Overleaf project. Left file tree, "Upload": add `paper/figures/fig_main.pdf` and `fig_bands.pdf` (into a folder `figures/`).
2. In `main.tex` preamble add: `\usepackage{booktabs}` and `\usepackage{graphicx}`.
3. Tables: open `paper/tables.tex` on your laptop. Copy ONE table at a time into `main.tex` where it belongs. Each has a `\label`, so refer to it with `Table~\ref{tab:main}`.
4. Figures (two columns wide):
```
\begin{figure*}[t]
  \centering
  \includegraphics[width=\textwidth]{figures/fig_main.pdf}
  \caption{Your own caption.}
  \label{fig:main}
\end{figure*}
```
5. Compile. Fix overfull boxes. Check the page count (4 pages + limitations etc.).

---------------------------------------------------------------------------------------------------

## PHASE 4: Sat 2 Jan to Thu 8 Jan: verify, anonymise, submit

### 4.1 Number check (1 hour)
For every number in the paper: find it in `paper/claims_ledger.md` or `results/day1_numbers.md`. If it differs by even 0.1, fix the paper (not the ledger).

### 4.2 Citation check (1.5 hours)
For each reference in `references.bib`: open `https://doi.org/<the DOI>`; confirm the title, authors, year and venue match your entry. Then confirm the paper really says what you claim it says (read its abstract and the relevant section). Remove any citation you cannot verify. A wrong citation is a worse problem than a missing one.

### 4.3 Anonymity checklist (30 min)
- No names, no "IUT", no GitHub/Render links, no "our previous work".
- Template option `\usepackage[review]{acl}` is on.
- Acknowledgements removed.
- PDF properties: open the PDF, File, Properties: the Author field must be empty.
- Figures: no embedded names. The files `fig_main.pdf` and `fig_bands.pdf` have none.
- Any extra material (code) must also be anonymous (see 4.5).

### 4.4 Read the paper once as a hostile reviewer (1 hour)
Ask: "is this claim supported by a table?", "what would I attack?", "does the Limitations section admit it?". Fix.

### 4.5 Anonymous code link (optional)
Only if you want to share code: use https://anonymous.4open.science (paste the repo link, it hides names). Test the link in a private window. Put only that link in the paper. If it is too much work, leave code out; a short paper does not require it.

### 4.6 Submit (Fri 9 Jan)
1. Log in to OpenReview. Find the NAACL 2027 SRW submission page (check https://naacl27-srw.github.io/ for the exact link).
2. Fill title, abstract, keywords, authors (your OpenReview profile). Choose "short paper".
3. Upload the anonymous PDF. Upload the proof of student status as the form directs (separate from the paper).
4. AI-use / checklist questions: answer truthfully, using your statement.
5. Submit. Screenshot the confirmation. Check your email.
6. If anything blocks you, email srw.naacl.2027@gmail.com the same day. You have until 11 Jan AoE as a buffer.

---------------------------------------------------------------------------------------------------

## If things go wrong
- **The audit shows the automatic scorer is often wrong:** report your human numbers next to the automatic ones, and say so. Tell Claude: we rescore.
- **You cannot finish writing:** cut Analysis (d) and the ablation table first. Never cut Limitations.
- **A number does not match:** the saved result files are the truth. Re-run `python notes/make_numbers.py` and `python scripts/make_paper_assets.py`.
- **You feel the paper is not ready by 20 Dec:** it is fine to aim for a later workshop. A weak submission hurts more than a late one.
