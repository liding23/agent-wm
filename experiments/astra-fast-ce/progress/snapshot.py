"""Read a compact progress snapshot on the experiment host. No writes or model calls."""
import json
import time
from pathlib import Path

ROOT = Path.cwd()
LEGACY_PROJECT_ROOT = Path("/nvme01/dingli/agent-wm")


def result_path(recorded_path):
    """Resolve archived 4090 paths inside the current project workspace."""
    path = Path(recorded_path)
    if path.is_relative_to(LEGACY_PROJECT_ROOT):
        return ROOT.parents[2] / path.relative_to(LEGACY_PROJECT_ROOT)
    return path


def read(path, default=None):
    if path.is_file():
        return json.loads(path.read_text())
    return default


def active_detail(directory, stage):
    decisions = directory / "decisions.jsonl"
    count = 0
    if decisions.exists():
        with decisions.open() as source:
            for line in source:
                if line.endswith("\n") and json.loads(line)["event"] == "model_decision":
                    count += 1
    progress = read(directory / "progress.json", {})
    config = read(directory / "effective_config.json", {})
    files = [f for f in (decisions, directory / "progress.json", directory / "astra_calls.jsonl") if f.exists()]
    # Snapshot the final complete control event even if the runner is appending.
    trace = directory / "execution_trace.jsonl"
    achieved = None
    if trace.is_file():
        with trace.open("rb") as stream:
            stream.seek(max(0, trace.stat().st_size - 16384))
            lines = stream.read().splitlines(keepends=True)
            for line in reversed(lines):
                if line.endswith(b"\n") and line.startswith(b"{"):
                    achieved = json.loads(line).get("achieved")
                    break
    pred = list(directory.glob("rounds/*/candidate-*/wm_result.json"))
    return dict(stage=stage, decisions=count, steps=progress.get("step", 0),
                budget=config.get("task", {}).get("budget", {}),
                last_event=max((p.stat().st_mtime for p in files), default=None),
                achieved=achieved, wm_rounds=len({p.parents[1] for p in pred}))


def summarize():
    batch = read(ROOT / "batch-progress.json")
    pending = read(ROOT / "runs.json")
    reused = read(ROOT / "reused.json")
    active = {v["run_id"]: v for v in batch["active"].values()}
    items = []
    for r in pending + reused:
        rid = r["run_id"]
        source = r.get("source")
        path = result_path(source or r["result_path"])
        result = read(path)
        parts = rid.split("__")
        item = dict(task=parts[1], group=parts[-1], repeat=int(parts[-2][6:]),
                    reused=bool(source), state="queued")
        if result:
            success = result.get("success")
            item.update(state="technical" if success is None else "passed" if success else "failed",
                        steps=result.get("steps"), outcome=result.get("status"))
        elif rid in active:
            item.update(state="active", **active_detail(path.parent, active[rid]["stage"]))
        elif source:
            item["state"] = "missing"
        items.append(item)
    alt = []
    cosmos = ROOT.parent / "astra-fast-cosmos3-20261128"
    c_batch = read(cosmos / "batch-progress.json", {})
    c_active = {v["run_id"]:v for v in c_batch.get("active", {}).values()}
    for record in read(ROOT / "alternate-wm-plan.json"):
        item = dict(wm=record["wm"], task=record["task"], repeat=record["repeat"], state=record["status"])
        path = result_path(record["result_path"]) if record.get("result_path") else None
        if item["wm"] == "cosmos3-nano" and (cosmos / "runs.json").exists():
            rid = f"{record['pair_id']}__repeat{record['repeat']:02}__E"
            path = cosmos / "runs" / rid / "result.json"
            item["state"] = "queued" if c_batch else "验证真实候选"
            if rid in c_active:
                item.update(state="active",group="E + Cosmos3-Nano",**active_detail(path.parent,c_active[rid]["stage"]))
        result = read(path) if path else None
        if result:
            success = result.get("success")
            item.update(state="technical" if success is None else "passed" if success else "failed",
                        steps=result.get("steps"),outcome=result.get("status"))
        alt.append(item)
    pidfile = ROOT / "batch.pid"
    alive = False
    if pidfile.exists():
        cmd = Path("/proc") / pidfile.read_text().strip() / "cmdline"
        try:
            alive = b"run_batch.py" in cmd.read_bytes()
        except FileNotFoundError:
            pass
    return dict(at=time.time(), batch=batch["state"], controller_alive=alive, items=items, alternatives=alt,
                retries=sum(1 for _ in ROOT.glob("technical-attempts/*/*/result.json")),
                cosmos3_inputs=sum(1 for _ in ROOT.glob("validation/cosmos3-motion/*/*/raw-actions.json")),
                cosmos25_ready=(ROOT / "validation/spoon-fork/checks.json").is_file())


if __name__ == "__main__":
    print(json.dumps(summarize(), separators=(",", ":")))
