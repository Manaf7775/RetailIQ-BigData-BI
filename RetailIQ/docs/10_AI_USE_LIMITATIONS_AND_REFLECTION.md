# AI use, limitations and reflection

## AI-use disclosure

Check your university's and lecturer's current AI rules and disclose in the form they require. The record below lists what the tools did; it does not describe your own learning or decisions.

| Date | Tool | What the AI did | How it was verified |
|---|---|---|---|
| 16 Dec 2026 | ChatGPT / Codex (from the original `AI_USE_LOG.md`) | Proposed sources and question, acquired data, wrote the original pipeline, dashboard, docs and 12-slide deck | Original logs in the private archive (`baseline_evidence/`) |
| 17 Dec 2026 | Claude (Anthropic), in a cloud workspace with read access to the handoff folder | Audited the handoff; reproduced the baseline; investigated the sheet overlap; rewrote the pipeline as the `retailiq` package; wrote unit, build, reproducibility, failure-path and browser tests; ran the benchmark; built the notebook, dashboard, Power BI kit, deck, speaker pack and these documents | Independent SQL check, 30 pytest tests, two clean builds, 15 browser checks, deck render inspection (`docs/09_TEST_EVIDENCE.md`). All runs were in the AI's Linux workspace, not on your PC. |

**Your verification (fill in honestly; do not tick anything you have not done):**

| Date | What you did | Result / what you changed |
|---|---|---|
| | Ran `.\run.ps1` on your Windows PC | |
| | Read `src/retailiq/overlap.py` and explained the pairing to yourself | |
| | Opened the dashboard and repeated the demo script | |
| | Checked three numbers on the slides against `reports/checks/independent_check.json` | |
| | Rehearsed the talk with a timer | |

## Limitations

* **Scope.** Booked invoice value, not profit, margin, cash received, verified returns or inventory. Credits include fees and manual adjustments.
* **Data.** One UK retailer, 1 Dec 2009 – 9 Dec 2011, frozen extract; December 2011 has 9 days; 22.8% of source lines have no customer ID; product descriptions vary per code.
* **Currency.** ECB daily reference rates are a reporting convention, not the transaction rate; 418,878 same-day matches are timed before publication; timestamps are assumed to be UK local time.
* **Inference.** Two Novembers do not prove seasonality; no causal claims; no conclusions about current markets.
* **Engineering.** Local batch only: no orchestration, no incremental loads, no ACID table format, no cloud deployment. Windows execution and Power BI were not verified in this run. Benchmark timings come from a 2-vCPU build machine.
* **Course basis.** The course Drive folder could not be opened; requirements come from the course map and the unofficial working description, so marks, weights and deadlines are unknown.

## Reflection questions (answer these yourself)

1. Before the overlap review, which number on your original slides would you have defended most confidently, and why did it turn out to be wrong?
2. Explain in two sentences, without notes, why DISTINCT would have been the wrong fix.
3. Which validation decision would you change if the data were live and refreshed daily?
4. Where did the line-type split change your recommendation, and what data would you need to confirm it?
5. What did the engine comparison teach you about when distributed processing is worth its cost?
6. Which part of the pipeline could you rebuild alone tomorrow, and which part would you still need to study?
7. What did you accept from the AI without checking at first, and what made you check it later?
8. If a lecturer asked you to cut the deck to 6 minutes, which three slides would you keep and why?
