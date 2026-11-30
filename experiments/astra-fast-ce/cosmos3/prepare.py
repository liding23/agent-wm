"""Derive the 8 paired formal E episodes from the frozen Astra6 Fast cohort."""
import json
from pathlib import Path

out=Path(__file__).resolve().parent
old=out.parent/"astra-fast-ce-20261128"
assert not (out/"batch.pid").exists()
configs=json.loads((old/"manifest.json").read_text())
configs.update(id=out.name,wm={"model":"nvidia/Cosmos3-Nano","revision":"e59a53c25979a090fa8706c9acc0c254a6e89b92",
    "domain":"bridge_orig_lerobot","hz":5,"tp_degree":4,"workers":["0,1,2,3","4,5,6,7"],
    "review_frames":"same first/middle/last times as E-Cosmos2.5","inference_steps":30,
    "conditioning":"current observed RGB only; later chunks start at the previous prediction",
    "seed":0,"chunk":"12 candidate actions plus 4 holds; discard generated hold frames"})
(out/"manifest.json").write_text(json.dumps(configs,indent=2))
for name in ("initial_references","texture_identity_fix.py"):
    p=out/name
    if not p.exists():
        p.symlink_to((old/name).resolve())
rows=[]
for r in json.loads((old/"alternate-wm-plan.json").read_text()):
    if r["wm"]!="cosmos3-nano":
        continue
    rid=r["pair_id"]+f"__repeat{r['repeat']:02}__E"
    suite=r["pair_id"].split("__")[0]
    label="RoboLab" if suite=="robolab_long" else "RobotArena"
    aref=out.parents[2]/"results/astra-baseline36/episodes"/label/r["task"]/f"repeat-{r['repeat']:02}"/"result.json"
    assert aref.is_file()
    rows.append(dict(run_id=rid,pair_id=r["pair_id"],suite=suite,task_id=r["task"],group="E",repeat=r["repeat"],
                     a_run_id=rid[:-1]+"A",a_result_path=str(aref),result_path=str(out/"runs"/rid/"result.json")))
rows.sort(key=lambda r:(r["repeat"],r["task_id"]!="scene54_revisit_10"))
assert len(rows)==8
(out/"runs.json").write_text(json.dumps(rows,indent=2))

def replace(source, before, after):
    assert before in source, before
    return source.replace(before, after)

for name in ("run_batch.py","run_episode.py","pilot_session.py"):
    src=(old/name).read_text().replace(old.name,out.name)
    if name=="run_batch.py":
        src=replace(src,"19800+gpu","19900+gpu")
        src=replace(src,"tasks=[(2,19166,q)]","tasks=[(2,19966,q)]")
    if name=="run_episode.py":
        src=replace(src,"        raw_request=vlm.request","        from transport import request_with_bridge_recovery\n        raw_request=vlm.request")
        src=replace(src,"response=raw_request(**kwargs)", "response=request_with_bridge_recovery(raw_request,lambda event: append(output/'transport_events.jsonl',event),**kwargs)")
        src=replace(src,"'requested_service_tier':'priority'","'world_model':'nvidia/Cosmos3-Nano','requested_service_tier':'priority'")
        src=replace(src,"'X-Pilot-Run':args.run_id","'X-Pilot-Run':'cosmos3__'+args.run_id")
        src=replace(src,"result.update(execution_gpu=","result.update(world_model='nvidia/Cosmos3-Nano',execution_gpu=")
    if name=="pilot_session.py":
        src=replace(src,"(19166,19176,19186)","(19966,19966,19966)")
        src=replace(src,"three_candidates_parallel_v1","three_candidates_two_tp4_workers")
    compile(src,name,"exec")
    (out/name).write_text(src)
print([r["run_id"] for r in rows])
