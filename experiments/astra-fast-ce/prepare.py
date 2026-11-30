"""Create the isolated fast C / E-Cosmos batch alongside the frozen experiment cohorts."""
import hashlib
import json
import shutil
from pathlib import Path

root = Path("/nvme01/dingli/agent-wm/ladder-work")
pilot = root / "pilot-step5"
old_c = pilot / "astra-long-failures-bcd-20261111"
old_e = pilot / "astra-e4-20261127"
out = pilot / "astra-fast-ce-20261128"
priority = ("scene54_revisit_10", "comp_ordered_bin_10")
out.mkdir(exist_ok=True)
assert not (out/"batch.pid").exists() and not (out/"runs").exists()
for name in ("logs", "initial_references", "validation"):
    (out / name).mkdir(exist_ok=True)
manifest = json.loads((old_e / "manifest.json").read_text())
manifest.update(id=out.name, groups=["C", "E"], service_tier="priority", reasoning_effort="medium",
                status="evaluation", parent_cohort=old_e.name, policy_concurrency=1)
(out / "manifest.json").write_text(json.dumps(manifest, indent=2))
rows = []
reused = []
for task in manifest["tasks"]:
    pair = task["pair_id"]
    a = root / ("astra-baseline36-renderfix" if task["suite"] == "robolab_long" else "astra-baseline36")
    ref = old_e / "initial_references" / pair
    if not ref.exists():
        ref = a / "initial_references" / pair
    assert (ref / "state.json").is_file() and (ref / "initial.png").is_file(), ref
    link = out / "initial_references" / pair
    if link.exists():
        assert link.resolve() == ref.resolve()
    else:
        link.symlink_to(ref.resolve())
    for repeat in range(1,5):
        a_id = f"{pair}__repeat{repeat:02}__A"
        suite_name = {"simplerenv_long":"SimplerEnv","robotarena_long":"RobotArena","robolab_long":"RoboLab"}[task["suite"]]
        a_result = root.parent / "results/astra-baseline36/episodes" / suite_name / task["task_id"] / f"repeat-{repeat:02}" / "result.json"
        assert isinstance(json.loads(a_result.read_text())["success"],bool), a_id
        for group, old in (("C",old_c),("E",old_e)):
            rid = a_id[:-1] + group
            prev = old / "runs" / rid / "result.json"
            if prev.exists() and isinstance(json.loads(prev.read_text()).get("success"),bool):
                reused.append(dict(run_id=rid,source=str(prev),sha256=hashlib.sha256(prev.read_bytes()).hexdigest()))
                continue
            rows.append(dict(run_id=rid,pair_id=pair,suite=task["suite"],task_id=task["task_id"],repeat=repeat,
                             group=group,a_run_id=a_id,a_result_path=str(a_result),result_path=str(out/"runs"/rid/"result.json")))
rows.sort(key=lambda r:(r["task_id"] not in priority, r["repeat"], priority.index(r["task_id"]) if r["task_id"] in priority else 2,r["group"],r["pair_id"]))
assert len(rows)+len(reused)==72
(out/"runs.json").write_text(json.dumps(rows,indent=2))
(out/"reused.json").write_text(json.dumps(reused,indent=2))

def write(name,text):
    if name.endswith(".py"):
        compile(text,name,"exec")
    (out/name).write_text(text)

for name in ("pilot_session.py","robolab_server.py","texture_identity_fix.py","wm_server.py","offline_weights.py","token_parallel.py","check_predictions.py","smoke_routes.py","start_wm.sh"):
    shutil.copy2(old_e/name,out/name)
shutil.copy2(old_c/"pilot_session.parallel.py",out/"c_session.py")
script=(old_e/"run_episode.py").read_text().replace(old_e.name,out.name).replace("19164","19864")
script=script.replace("assert group == 'E'","assert group in ('C','E')")
script=script.replace("from pilot_session import PilotSession","if group == 'E':\n            from pilot_session import PilotSession\n        else:\n            from c_session import PilotSession")
script=script.replace("'bridge_concurrency_limit':1","'bridge_concurrency_limit':1,'requested_service_tier':'priority','reasoning_effort':'medium'")
script=script.replace("response=raw_request(**kwargs)","response=raw_request(**kwargs)\n                assert response.pilot['requested_service_tier']=='priority' and response.pilot['model_requested']=='gpt-6-astra'")
write("run_episode.py",script)
script=(old_e/"run_batch.py").read_text().replace(old_e.name,out.name).replace("19100+gpu","19800+gpu")
start=script.index(' selected=sorted(rows')
end=script.index(' with concurrent.futures',start)
script=script[:start]+''' for row in rows:q.put(row)
 tasks=[(2,19166,q)]
'''+script[end:]
write("run_batch.py",script.replace("final['completed']==4","final['completed']==len(rows)"))
print(json.dumps(dict(path=str(out),pending=len(rows),reused=len(reused),first=rows[0]['run_id'])))
