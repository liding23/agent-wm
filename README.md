# Agent + World Models

Research workspace for studying whether action-conditioned world models improve long-horizon robotic agents.

**Status: work in progress · private development · updated 2026-12-24**

This repository tracks experimental evidence, protocol decisions, and implementation releases. The current snapshot contains an audited Astra-only baseline, an archived B/C/D follow-up and evaluation utilities. The integrated planning pipeline and a portable installation are still under development. No paper or public release is available yet.

[中文进展](docs/PROGRESS.md) · [Protocol](docs/PROTOCOL.md) · [Results](experiments/astra-baseline36/README.md) · [Reproduction](docs/REPRODUCIBILITY.md) · [Roadmap](ROADMAP.md)

## Research question

Does predicting candidate action outcomes help a vision-language agent select better actions? The planned comparison separates candidate generation, extra model review, and world-model predictions.

| Group | Decision process | Evaluation status |
|---|---|---|
| A | Original GPT-Policy / Astra, without a world model | 36 episodes completed |
| B | Generate K candidates; execute the first-ranked proposal | 4/9 failure follow-up runs completed |
| C | Generate K candidates; Astra reviews without predictions | 4/9 failure follow-up runs completed |
| D | Generate K candidates; world model predicts; Astra reviews | 4/9 failure follow-up runs completed |

Initial planning settings: K=3 candidates, L=1 tool per prediction, execute one tool and observe again. D−A measures the full intervention; D−C isolates the additional contribution of predictions. The [archived B/C/D follow-up](experiments/astra-long-failures-bcd/README.md) covers 12 of 27 planned runs on a selected subset of failed A episodes. The full comparison is pending.

## Verified baseline

Nine fixed task/layout settings, four policy repetitions each; all 36 episodes belong to group A.

| Environment | Task | Success |
|---|---|---:|
| SimplerEnv | all1_plate | 4/4 |
| SimplerEnv | split5 | 3/4 |
| SimplerEnv | relay10e | 3/4 |
| RobotArena | scene36_1goal | 3/4 |
| RobotArena | scene45_except_5 | 1/4 |
| RobotArena | scene54_revisit_10 | 0/4 |
| RoboLab | comp_plate_1 | 4/4 |
| RoboLab | comp_route_5 | 1/4 |
| RoboLab | comp_ordered_bin_10 | 0/4 |
| **Total** | **9 tasks × 4 repetitions** | **19/36 (52.8%)** |

These are repeated policy runs on fixed layouts, not a full LADDER score or evidence of generalization to new layouts. Astra was accessed through a local Codex bridge using gpt-6-astra / medium. History serialization and generation-parameter handling differ from a direct model API. Wall-clock times include transport recovery and are unsuitable for model-speed comparisons.

RoboLab results were rerun after a texture timestamp repair. Superseded rendering failures and interrupted episodes are excluded. The final collection retains 24 unaffected episodes and 12 repaired RoboLab episodes.

## World-model readiness

| Model | Recorded validation | LADDER readiness |
|---|---|---|
| Cosmos 2.5 | Action-conditioned prediction and executed-motion checks in three environments | Adapter checks completed; B/C/D benchmark pending |
| Cosmos 3 Nano | Official action-conditioned sample inference | LADDER adapter pending |
| Ctrl-World | Native DROID sample inference | Unified interface pending |
| JEPA-WMs | Native encoding, action-conditioned prediction, decoding | Unified interface pending |
| PointWorld | Two checkpoints loaded; synthetic RGB-D forward checks | Real observation/action integration pending |

Deployment checks do not establish task success rates. See [model status](docs/MODELS.md).

## Inspect this snapshot

Python 3.10+; no third-party Python packages required:

```bash
python3 scripts/summarize_results.py
python3 scripts/verify_artifacts.py /path/to/astra-baseline36
```

The first command recomputes scores and validates the compact records. The second checks original result-file hashes against a locally available final artifact collection.

## Repository map

```text
docs/                         Progress, protocol, deployment and reproduction notes
experiments/astra-baseline36/  Compact episode data, result hashes and interpretation
experiments/astra-long-failures-bcd/  Archived B/C/D follow-up metrics
experiments/historical-a800/   Recovered experiment preparation and audit scripts
configs/                      Machine-readable baseline description
scripts/                      Result summaries and artifact verification
.github/                      Experiment issue and pull-request templates
ROADMAP.md                    Research and release milestones
CHANGELOG.md                  Evidence-backed updates
CONTRIBUTING.md               Iteration and experiment-record rules
```

Large artifacts, model weights, external repositories, environments, and credentials remain outside Git. The server's authoritative artifact collection is described in [storage notes](docs/STORAGE.md).

## Attribution and release

Built on LADDER, GPT-Policy, and the respective world-model projects. See [third-party notes](docs/THIRD_PARTY.md). Upstream materials retain their own licenses. No repository-wide distribution license has been selected for this private development snapshot; license review is a release milestone. Citation metadata will be added when a paper title, authors, and persistent identifier are finalized.
