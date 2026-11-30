"""Run Cosmos3-Nano forward dynamics on a frozen E action candidate."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

import imageio.v2 as imageio
import numpy as np
from PIL import Image

from cosmos3_motion import raw_bridge_actions

BASE = Path("/nvme01/dingli/agent-wm")


def predict(case, devices):
    start = time.monotonic()
    plan_file = case/"wm_input.json"
    plan = json.loads(plan_file.read_text())
    actions = raw_bridge_actions(plan)
    if len(actions) != 12 * plan["chunk_count"] or plan["wm_hz"] != 5:
        raise ValueError("Unexpected candidate horizon or prediction frequency")
    initial = case/plan["initial_image"]
    frame = np.asarray(Image.open(initial).convert("RGB"))
    rendered = []
    for lo in range(0,len(actions),12):
        chunk = case/f"cosmos3-chunk-{lo//12:02d}"
        chunk.mkdir(exist_ok=True)
        Image.fromarray(frame).save(chunk/"start.png")
        # The native API takes a video. Every conditioning frame is the same
        # current observation (or the previous predicted endpoint).
        subprocess.run(["ffmpeg","-loglevel","error","-y","-loop","1","-framerate","5","-i",str(chunk/"start.png"),
                        "-frames:v","17","-threads","1","-pix_fmt","yuv444p",str(chunk/"conditioning.mp4")],check=True)
        original=actions[lo:lo+12]
        hold=[0,0,0,1,0,0,0,1,0,float(original[-1,9])]
        padded=np.vstack([original,np.tile(hold,(4,1))])
        path=chunk/"bridge-actions.json"
        path.write_text(json.dumps(padded.tolist()))
        cmd=["bash",str(BASE/"cosmos3-run.sh"),"--prompt","A stationary camera observes a robot arm manipulating objects.",
             "--vision-path",str(chunk/"conditioning.mp4"),"--action-mode","forward_dynamics",
             "--action-path",str(path),"--action-chunk-size","16","--domain-name","bridge_orig_lerobot",
             "--resolution-tier","256","--fps","5","--num-inference-steps","30","--guidance-scale","1.0",
             "--flow-shift","10.0","--seed","0","--output",str(chunk)]
        with (chunk/"inference.log").open("ab") as log:
            subprocess.run(cmd,env={**os.environ,"CUDA_VISIBLE_DEVICES":devices},stdout=log,stderr=log,check=True,timeout=750)
        with imageio.get_reader(chunk/"sample.mp4") as reader:
            frames=[np.asarray(f) for f in reader]
        if len(frames)!=17 or not np.isfinite(frames).all() or np.std(frames[12])<1:
            raise ValueError("Invalid generated clip")
        rendered.extend(frames[:13] if lo==0 else frames[1:13])
        frame=frames[12]
    imageio.mimwrite(case/"prediction.mp4",rendered,fps=5,macro_block_size=1)
    refs=[]
    for i in (0,len(rendered)//2,len(rendered)-1):
        path=case/f"predicted-frame-{i:03d}.png"
        Image.fromarray(rendered[i]).save(path)
        refs.append({"path":str(path),"time_s":i/5})
    res=dict(status="completed",model="nvidia/Cosmos3-Nano",gpu_ids=devices,frames=len(rendered),
             chunks=plan["chunk_count"],review_frames=refs,input_sha256=hashlib.sha256(plan_file.read_bytes()).hexdigest(),
             initial_sha256=hashlib.sha256(initial.read_bytes()).hexdigest(),future_observations_used=False,
             inference_wall_s=time.monotonic()-start,seed=0)
    tmp=case/"wm_result.tmp"
    tmp.write_text(json.dumps(res,indent=2))
    tmp.replace(case/"wm_result.json")
    return res
