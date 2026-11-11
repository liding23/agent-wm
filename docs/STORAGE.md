# Storage and artifact policy

## Server layout

Current project root: `/nvme01/dingli/agent-wm`.

| Location relative to root | Role |
|---|---|
| ladder-work/ | Benchmark source, simulators, environments, original execution records |
| cosmos25-work/, cosmos3-work/ | Model-specific source, environments, weights and outputs |
| ctrl-world-work/, jepa-wms-work/, pointworld-work/ | Independent model deployments |
| shared/ | Shared model assets |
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

The 36 result-file hashes in this repository link compact records to the original archive. They are not an external backup of the archive.

## Storage snapshot: 2026-11-11

Project uses approximately 287 GB; cache uses 102 GB, including roughly 92 GB under cache/uv. The /nvme01 filesystem has about 100 GB free. The /infini-data mount is read-only. Instance-release retention and off-server artifact backup have not been established in this review.
