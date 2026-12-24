# Astra long-task failure follow-up

The paused follow-up selected nine failed A episodes and planned one repeat each for B, C and D. Each run reset to the corresponding fixed layout and seed with the A budget. B took the first of three candidates, C asked Astra to review the candidates, and D added Cosmos Predict2.5 predictions to the review.

| Group | Completed | Planned | Successes among completed |
|---|---:|---:|---:|
| B | 4 | 9 | 1 |
| C | 4 | 9 | 0 |
| D | 4 | 9 | 1 |
| Total | 12 | 27 | 2 |

[Episode metrics](episodes.csv) contain the 12 completed runs. The other 15 planned runs were pending at the archived pause. The comparison is descriptive for a post-hoc failure subset. A benchmark-wide result or a causal estimate would require the planned evaluation.

The authoritative archive is `results/astra-long-failures-bcd/` under the [A800 project root](../../docs/STORAGE.md). The source `results.csv` has SHA-256 `dd7898b3f8a60cfb8584bfb0cb91ce7801541f42850740835cff8d103581cf28`. This export retains the recorded metrics and run identifiers and omits the machine-specific `result_path` column. The summary timestamp is `2026-11-23T08:43:19.563760+00:00`. The archived audit at `2026-11-13T13:24:58.871921+00:00` recorded all 12 completed runs as passing its checks, and the audit and export contain the same run IDs.
