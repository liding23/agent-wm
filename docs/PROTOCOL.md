# Experimental protocol

## Completed cohort: astra-baseline36

- Nine frozen task/layout settings across SimplerEnv, RobotArena, and RoboLab.
- Four policy repetitions per task; 36 episodes, all group A.
- Original GPT-Policy through a local Codex bridge: gpt-6-astra, medium reasoning.
- Success is the environment's completion signal, never the policy's verbal declaration.
- Qualified records: 24 unaffected episodes plus 12 RoboLab reruns.
- Preserve original run IDs and configs in the external archive. This repository uses compact episode IDs and relative artifact paths.

The task names and repetition counts are recorded in the committed episode table. Exact layouts, reset states, prompts, and effective settings must be recovered from frozen server manifests and per-episode records before claiming a portable reproduction.

## Planned intervention

| Group | Selection mechanism |
|---|---|
| A | Original policy; no world model |
| B | K proposals; select proposal rank 1 |
| C | K proposals; Astra review; no world model |
| D | K proposals; action-conditioned predictions; Astra review |

Initial K=3, L=1, one prediction sample per candidate, one executed tool per replanning round. Reviewer selects a candidate without editing its action. Predicted and executed actions must use the same target and gripper command. Localization reads current observations and does not invoke the world model. Only executed actions and actual feedback enter real history. Simulator hidden state and success labels are restricted to scoring.

Cosmos 2.5 is the first integration target, with frozen weights and no LADDER post-training in the initial comparison. Other models require separately validated observation, action, timing, and gripper adapters.

## Freeze before evaluation

Record code commits; model revisions and weight hashes; task/layout/reset manifests; prompt hashes; tool definitions; control and decision budgets; K/L; prediction resolution, horizon, steps and guidance; retry/fallback rules; hardware and concurrency.

Use the same task/layout/reset conditions and execution budgets across compared groups. Preserve failed attempts and distinguish infrastructure errors from policy outcomes. Changes motivated by evaluation results must identify affected tasks as development tasks.

The historical pilot proposal defined four groups × nine tasks × one layout = 36 total episodes. The completed A-only cohort instead has nine tasks × four repetitions = 36 episodes. The next comparison's repetition count has not been frozen.

## Metrics

Report success counts and denominators, subgoal progress, tool/control counts, and terminal status. Determine causal failure categories from traces/video rather than terminal labels alone.

Record proposal, prediction, review, execution, rendering, transport and queue time separately when observable. Include retries and failures in request counts and costs. Missing provider fields stay unavailable. Do not infer model inference speed from bridge wall-clock measurements.

Primary planned contrasts: D−A and D−C. Broader claims require paired results, uncertainty estimates, additional layouts, and appropriate compute/cost controls.

## Known baseline limitations

History is serialized by the bridge; the original max_tokens limit is not strictly enforced and temperature is not forwarded. Therefore this is a bridge-mediated baseline, not a direct API replication.

Five qualified RoboLab episodes experienced three connection failures each (15 total). The existing audit found retries on the same pending decision, without intervening control actions, duplicated accepted decisions, or additional decision budget.
