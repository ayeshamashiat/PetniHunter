# guard_fast vs guard (run 2026-12-24)

- items compared: 80 test questions that match a template (0 skipped, they need the LLM extractor)
- identical decisions and text: 80/80
- differences after one re-run: 0 (rows with a network error: 0)

## speed, 80 items one at a time, nothing cached between questions

| version | seconds per item | web requests per item |
|---|---|---|
| guard.py | 1.34 | 3.2 |
| guard_fast.py | 1.05 | 2.1 |

Timing depends on the network and the time of day; run both on the same day.
