# Iteration workflow

Use an issue to define a concrete change or experiment and its acceptance criteria. Make focused commits or pull requests. Update progress and the changelog when evidence changes.

Each experiment should record an ID, objective, code/config revision, tasks/layouts/resets, model pins, prompts, budgets, hardware, retries, artifact location and metrics. Separate development checks from evaluation.

Keep original results immutable. Corrected cohorts get a new experiment ID, a reason, inclusion/exclusion rules and a mapping to prior records. Never overwrite failed runs or silently change denominators. Link new metrics to artifact hashes.

For changes affecting scoring, run result validation. For runtime changes, perform an independent observation/action check and a small episode before broad evaluation. For documentation-only changes, verify factual claims and relative links.

Do not commit credentials, private connection details, upstream environments, weight files, videos or bulk traces. The public release license and artifact distribution plan remain pending.
