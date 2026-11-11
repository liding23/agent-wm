# Astra baseline: 36 episodes

Cohort: nine fixed task/layout settings, four policy repetitions each; all group A. Finalized and audited 2026-11-10; archive hashes rechecked 2026-11-11.

- Completed: 36/36.
- Success: 19/36 (52.8%).
- SimplerEnv: 10/12; RobotArena: 4/12; RoboLab: 5/12.
- Unaffected episodes retained: 24; repaired RoboLab reruns: 12.
- Infrastructure failures in qualified outcomes: 0.
- Recovered connection failures: 15 across five qualified episodes.

## Files

- episodes.json: compact structured records, relative archive paths and SHA-256 values.
- episodes.csv: the same records for inspection.
- ../../configs/astra-baseline36.json: cohort metadata and interpretation.
- ../../scripts/summarize_results.py: recompute success and terminal statuses.
- ../../scripts/verify_artifacts.py: verify original result.json files.

Original trajectories, calls, initial frames, videos, detailed configs and audits remain in the external archive described in ../../docs/STORAGE.md. This compact export does not include raw model calls.

## Non-success terminal statuses

| Status | Count | Interpretation |
|---|---:|---|
| task_budget_exhausted | 4 | Control-step budget exhausted |
| policy_completed | 6 | Policy stopped as complete; environment did not score success |
| policy_give_up | 4 | Policy abandoned the task |
| policy_budget_exhausted | 3 | Original 300-decision policy budget exhausted |

Terminal labels describe stopping behavior, not a verified causal failure mechanism.

## Repair and transport audit

Zero timestamps on original RoboLab texture files triggered incorrect material reuse. Byte-identical copies with positive timestamps restored appearance; original assets were preserved. Task layouts, geometry, budgets and original policy stayed fixed. The accepted collection excludes previous RoboLab results and interrupted attempts.

The transport audit records retries at the same pending decision without intervening actions, duplicated accepted decisions, or added decision budget. Request attempts include failed transport requests. Wall-clock time includes reconnection waits.

## Limits

This cohort measures repeated policy behavior on nine fixed layouts. It provides no B/C/D comparison, world-model benefit estimate, complete LADDER score or new-layout generalization result. Bridge parameter handling differs from direct API calls.
