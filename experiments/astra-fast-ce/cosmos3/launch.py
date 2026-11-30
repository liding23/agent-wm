"""Start the formal single-policy queue only after both real forks are verified."""
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

root=Path(__file__).resolve().parent
guard=(root/"launch.lock").open("a")
fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
sets=list((root/"validation").glob("*/checks.json"))
while len(sets)<2:
    pid=(root/"validate.pid").read_text().strip()
    proc=Path("/proc")/pid/"stat"
    if not proc.exists() or proc.read_text().split(") ")[-1].startswith("Z "):
        raise RuntimeError("Validation stopped, see logs/validate.log")
    time.sleep(4)
    sets=list((root/"validation").glob("*/checks.json"))
for p in sets:
    rows=json.loads(p.read_text())
    assert len(rows)==3 and len({x["initial_sha256"] for x in rows})==1
    assert {x["gpu_ids"] for x in rows}=={"0,1,2,3","4,5,6,7"}
    assert all(x["status"]=="completed" and not x["future_observations_used"] for x in rows)
    digests={hashlib.sha256(Path(x["review_frames"][-1]["path"]).read_bytes()).hexdigest() for x in rows}
    assert len(digests)>1,"Distinct candidates yielded identical final frames"
assert json.load(urllib.request.urlopen("http://127.0.0.1:19864/",timeout=10))["status"]=="ready"
print("Six real candidate clips verified; launching formal queue",flush=True)
subprocess.run([sys.executable,"-u","run_batch.py"],cwd=root,check=True)
