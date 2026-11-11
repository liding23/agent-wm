# Research and release roadmap

Updated 2026-11-11. Checkboxes indicate evidence-backed completion, not intentions.

## 0 — Establish the baseline

- [x] Deploy and run limited checks in three environments.
- [x] Complete A-only baseline: nine tasks × four repetitions.
- [x] Repair RoboLab rendering and replace its 12 episodes.
- [x] Audit and organize 36 qualified episodes.
- [x] Commit compact results and result-file hashes.
- [x] Recompute 19/36 from committed records.

## 1 — Explain the baseline

- [ ] Review failure videos/traces and annotate causal failure categories.
- [ ] Extract per-task subgoal progress and decision/tool counts.
- [ ] Record prompt/reset/config provenance in a portable manifest.
- [ ] Select representative success/failure examples with artifact references.

## 2 — Validate the planning pipeline

- [ ] Export and review project-owned adapters and runners.
- [ ] Implement K=3 proposals and B/C/D selection paths.
- [ ] Check prediction/execution action equivalence and history isolation.
- [ ] Test retry, invalid-candidate and world-model fallback behavior.
- [ ] Freeze configs, paired resets, repetition count and cost budget.

## 3 — Evaluate

- [ ] Run a small independent paired acceptance study.
- [ ] Complete the agreed B/C/D comparison.
- [ ] Report D−A and D−C with per-task evidence and costs.
- [ ] Run action/prediction diagnostics and appropriate ablations.
- [ ] Decide whether additional layouts or models are warranted.

## 4 — Prepare the paper release

- [ ] Establish off-server artifact backup and download hosting.
- [ ] Reproduce installation and one episode on a fresh environment.
- [ ] Review third-party licenses and select project distribution license.
- [ ] Finalize title, authors, paper link and citation metadata.
- [ ] Prepare diagrams, qualitative examples, limitations and model settings.
- [ ] Review contents before changing visibility or creating a public release.
