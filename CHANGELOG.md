# Changelog

## 2026-12-24 — Repository sync

- Imported the audited B/C/D follow-up metrics, baseline archive hashes and selected historical scripts from A800. The B/C/D follow-up was paused after 12 of 27 planned runs.
- Added the local Claude helper and its gateway documentation.

## 2026-11-30 — A800 migration

- Moved the experiment workspace and original evidence to a800-tr1. Recorded the stop state and preserved the project-owned experiment tooling. See [storage notes](docs/STORAGE.md).

## 2026-11-27 — Simplified E pilot

- Started a separate four-episode Astra6 evaluation with optional Cosmos 2.5 prediction. Both suite reset checks passed. Direct and three-proposal branches were checked before launch, including a three-candidate replay across eight GPUs. See [experiment notes](experiments/astra-e4/README.md).

## 2026-11-11 — Initial private research snapshot

- Created a private repository for ongoing paper-style development.
- Recorded the audited 36-episode Astra-only baseline: 19 successes.
- Imported compact episode metrics and original result-file SHA-256 values.
- Added result summarization and external result-file verification tools.
- Documented protocol, model readiness, storage layout and reproduction gaps.
- Added experiment and pull-request templates for subsequent iterations.

Historical deployment checks and the 2026-11-10 finalization are described in docs/PROGRESS.md. B/C/D evaluation and a portable runtime release remain pending.
