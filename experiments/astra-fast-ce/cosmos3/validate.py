import concurrent.futures
import hashlib
import json
from pathlib import Path
import shutil
import requests

root=Path(__file__).resolve().parent
src=root.parent/"astra-fast-ce-20261128"
cases=json.loads((src/"alternative-inputs.json").read_text())
for task,group in cases.items():
    inputs=[]
    for i,files in enumerate(group["candidates"]):
        case=root/"validation"/task/f"candidate-{i}"
        case.mkdir(parents=True,exist_ok=True)
        for name,info in files.items():
            shutil.copyfile(info["path"],case/name)
            assert hashlib.sha256((case/name).read_bytes()).hexdigest()==info["sha256"]
        inputs.append(case)
    def run(case):
        result=case/"wm_result.json"
        if not result.is_file():
            reply=requests.post("http://127.0.0.1:19966/predict",json={"case":str(case)},timeout=1800)
            reply.raise_for_status()
        x=json.loads(result.read_text())
        assert x["model"]=="nvidia/Cosmos3-Nano" and x["input_sha256"]==hashlib.sha256((case/"wm_input.json").read_bytes()).hexdigest()
        assert [r["time_s"] for r in x["review_frames"]]==[0,(x["frames"]//2)/5,(x["frames"]-1)/5]
        return x
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results=list(pool.map(run,inputs))
    assert {r["gpu_ids"] for r in results}=={"0,1,2,3","4,5,6,7"}
    (root/"validation"/task/"checks.json").write_text(json.dumps(results,indent=2))
    print(task,"passed",flush=True)
