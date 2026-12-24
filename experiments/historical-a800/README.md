# Historical A800 experiment scripts

These project-owned scripts were recovered from the A800 deployment archive described in the [storage notes](../../docs/STORAGE.md). Their paths below this directory mirror the paths below the deployment root. The export normalizes line endings and trailing blank lines.

- `prepare_astra36.py` and `ladder-work/astra-baseline36/` record baseline preparation, aggregation and audit logic.
- `ladder-work/astra-baseline36-renderfix/` records the texture timestamp workaround and the scripts used to check transport recovery, audit results and summarize the repaired baseline.
- `ladder-work/pilot-step4/` records the task manifest freeze. `ladder-work/pilot-step5/` contains post-run summarization and candidate audits.

The scripts were written for the original 4090 deployment. They reference historical paths or require adjacent run artifacts, upstream LADDER modules, a simulator or tools such as `ffprobe`. Several scripts write reports or alter input files. Use [the current verification commands](../../docs/REPRODUCIBILITY.md) to inspect archived results.
