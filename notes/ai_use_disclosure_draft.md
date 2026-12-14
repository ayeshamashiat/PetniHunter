# AI-use disclosure: factual draft

> **Ayesha: this is a list of facts, not text to paste. The SRW guidelines say AI assistance never transfers responsibility away from the authors, and undisclosed generated material can lead to desk rejection. Check every line is true, correct anything, and write the final wording yourself. Do not submit a statement you have not verified.**

## Facts to state (edit to match what really happened)
- **Code:** the original PetniHunter code (guard, dataset scripts, baselines, web demo) was generated with Claude (Anthropic), under the author's direction. *[Say how much you changed/reviewed.]*
- **Analysis code, Dec 2026:** `scripts/evaluate.py`, `scripts/make_exclusions.py` and the analysis scripts in `notes/` were written by Claude Code during this study and run by the author. *[Say whether you read and understood each.]*
- **Data:** ghost entity names were invented by Qwen3.5-4B (via Tinker) and filtered against Bangla Wikipedia. Real entities and gold answers come from Wikidata. The answer model in all baselines is Qwen3.5-4B (Tinker).
- **Writing:** the first LaTeX draft was written by Claude; each section is rewritten by the author. *[Update when true.]*
- **Literature search / planning:** Claude was used to survey related work and plan experiments. *[Every citation must be checked by you against the real paper.]*
- **Responsibility:** the authors take full responsibility for all claims, numbers and citations.

## Where to put it
- Ethics Statement of the paper (outside the page limit).
- The AI-assistance question on the OpenReview submission form.
