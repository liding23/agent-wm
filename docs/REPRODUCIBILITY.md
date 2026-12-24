# Reproducibility

## What is runnable here

`python3 scripts/summarize_results.py` validates the committed compact episode table and recomputes task/environment/overall success counts.

`python3 scripts/verify_artifacts.py ARTIFACT_ROOT` verifies the 36 original result.json files against committed SHA-256 values. It requires access to the final external artifact collection. It does not verify all 397 archive files; use the [archived checksum list](../experiments/astra-baseline36/file-checksums.json) for that full audit.

This snapshot does not include a portable agent launcher, a complete runtime export, or model weights. It cannot yet reproduce a closed-loop evaluation from a fresh machine.

## Existing server runtime

The historical deployment root was `/nvme01/dingli/agent-wm`. The archive is on [A800](STORAGE.md). The deployment README and effective episode configs describe the original runtime. Runtime scripts may write outputs; inspect them before rerunning archived experiments.

| Component | Recorded environment | PyTorch / CUDA |
|---|---|---|
| SimplerEnv / controller | ladder-work/venv | 2.5.1 / 12.4 |
| RobotArena | ladder-work/arena-env/.venv | 2.7.0 / 12.8 |
| RoboLab | ladder-work/robolab-env/.venv | 2.11.0 / 12.8 |
| Cosmos 2.5 | cosmos25-work/source-code/.venv | 2.7.0 / 12.8 |
| Cosmos 3 | cosmos3-work/.venv | 2.11.0 / 12.8 |

Recorded driver: 550.127.08. RoboLab uses Isaac Sim 6.0.0.1. These versions passed limited observed checks; complete compatibility is not established.

## Recorded source pins

| Component | Commit / revision |
|---|---|
| LADDER | 8703b9d02bfe5e20b7d544bd5ecd71234586246a |
| GPT-Policy | ae455319966b45acd8795949e0ea9f6f1c64aa6e |
| Cosmos 2.5 | a2c298b0a3df3778b973fe65e9e58877b292d8a7 |
| Diffusers | f7fc4389e508cad81bec8e7354aeacf8ddbcdcc0 |
| Cosmos 3 Nano weights | e59a53c25979a090fa8706c9acc0c254a6e89b92 |
| OpenPI client | aa6420561529593114160d05e5ad155792b272f3 |

Pins are transcribed from deployment records. Local patches and dependency overrides still need a reviewed export. Cosmos 2.5 and RoboLab have documented dependency metadata conflicts despite passing selected runtime checks.

## Portable release work

1. Export project-owned adapters and runners with provenance and reviewed patches.
2. Provide exact dependency locks, asset acquisition instructions, and model licenses.
3. Export frozen configs with machine-local paths parameterized and credentials removed.
4. Verify observation/action axes, units, gripper encoding and timing independently.
5. Reproduce a fresh single episode, then a small paired comparison.
6. Publish artifact acquisition instructions and a verified release manifest.
