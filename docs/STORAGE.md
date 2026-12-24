# Storage and artifact policy

## Server layout

The current project root is `/share/liujun/dingli/agent-wm` on `a800-tr1`. The 4090 workspace at `/nvme01/dingli/agent-wm` is the historical source of the 2026-11-30 migration.

| Location on a800-tr1 | Contents |
|---|---|
| `repo/` | Git checkout of the private project repository |
| `results/astra-baseline36/` | Audited A baseline with original videos, traces and checksums |
| `results/astra-long-failures-bcd/` | Organized B/C/D pilot records |
| `ladder-work/pilot-step5/` | Original C/E and Cosmos3 pilot runs, interrupted attempts and replay audits |
| `local-artifacts/` | Supplementary analyses and reports from the local workspace |
| `.migration/` | Transfer checksums, per-file manifests and verification report |

The migration covers code and source snapshots, experiment configurations, simulator assets, logs, reports, videos and trajectories. Model weights, credentials, package caches, virtual environments and upstream Git metadata were excluded. Historical records retain the original paths and run IDs. For archived files with identical content, large files may share an inode on the destination.

The experiment queue was stopped before the migration. Relaunching a batch requires rebuilding its environments, provisioning weights separately, and checking the old absolute paths and GPU assignments on a800-tr1.

| Location relative to root | Role |
|---|---|
| ladder-work/ | Benchmark source, simulator assets, build inputs and original execution records |
| cosmos25-work/, cosmos3-work/ | Model-specific source, configuration and outputs |
| ctrl-world-work/, jepa-wms-work/, pointworld-work/ | Independent model deployments |
| shared/ | Shared assets when provisioned |
| cache/ | Package/download caches |
| logs/ | Deployment and dependency records |
| results/astra-baseline36/ | Authoritative organized baseline artifact collection |

The project root is a deployment workspace, not a single Git repository. Several upstream components have independent repositories; others use pinned source snapshots. Avoid moving working directories before checking absolute-path dependencies.

## Baseline artifact lineage

- Final entry point: `results/astra-baseline36/`.
- Repair execution and audit workspace: `ladder-work/astra-baseline36-renderfix/`.
- Historical runs and excluded RoboLab results: `ladder-work/astra-baseline36/`.
- First episode and early checks: `ladder-work/pilot-step5/`.

The final collection is an independent copy, not a symlink. MANIFEST.json maps organized episodes to historical origins; provenance/file-checksums.json lists hashes of 397 copied files. Raw embedded historical paths remain unchanged.

Every final episode includes execution_trace.jsonl, decisions.jsonl, astra_calls.jsonl, episode.mp4, result.json, initial.png, INFO.txt and auxiliary details. Do not aggregate every historical run directory as if all were qualified evaluation episodes.

## What belongs in Git

Keep project-owned source, reviewed configs, compact per-episode metrics, checksums, summaries and experiment decisions. Keep credentials, model weights, environment directories, caches, raw videos and bulk traces outside Git. New large-artifact releases should have a manifest, checksum and stable download location.

The 36 result-file hashes in this repository link compact records to the original archive. The [397-file checksum list](../experiments/astra-baseline36/file-checksums.json) retains destination paths, sizes and hashes from the archived provenance manifest. See the [B/C/D metrics export](../experiments/astra-long-failures-bcd/README.md) and [historical scripts](../experiments/historical-a800/README.md) for other material recovered from A800.

## Storage snapshot: 2026-11-11

Project uses approximately 287 GB; cache uses 102 GB, including roughly 92 GB under cache/uv. The /nvme01 filesystem has about 100 GB free. The /infini-data mount is read-only. This snapshot predates the a800-tr1 migration.
