"""Replay a recorded three-action fork before formal scoring, without stepping the robot."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import shutil
import requests

out = Path(__file__).resolve().parent
old = out.parent/'astra-long-failures-bcd-20261111'
src = next((old/'runs').glob('robotarena_long__scene54*01__D'))/'rounds/001'
evidence = out/'validation/spoon-fork'
evidence.mkdir(parents=True, exist_ok=True)
devices = set()
jobs = []
for i, port in enumerate([19166,19176,19186]):
    endpoint = f'http://127.0.0.1:{port}'
    status = requests.get(endpoint,timeout=5).json()
    assert status['status']=='ready' and min(status['tokens_by_device'])>0
    devices.update(status['gpu_ids'].split(','))
    case = evidence/f'candidate-{i}'
    case.mkdir(exist_ok=True)
    for name in ('wm_input.json','initial.png'):
        shutil.copyfile(src/case.name/name,case/name)
    jobs.append((endpoint,case))
assert devices==set('01234567')

def run(job):
    endpoint,case=job
    r=requests.post(endpoint+'/predict',json={'case':str(case)},timeout=600)
    r.raise_for_status()
    result=r.json()
    assert result['status']=='completed' and len(result['review_frames'])==3
    expected=json.loads((src/case.name/'wm_result.json').read_text())
    assert result['input_sha256']==expected['input_sha256'] and result['frames']==expected['frames']
    import numpy as np
    from PIL import Image
    errors=[]
    for a,b in zip(result['review_frames'],expected['review_frames']):
        assert a['time_s']==b['time_s']
        left,right=[np.asarray(Image.open(x['path']).convert('RGB'),dtype='float32') for x in (a,b)]
        errors.append(float(np.abs(left-right).mean()))
    return dict(gpus=result['gpu_ids'],frames=result['frames'],input_sha256=result['input_sha256'],historical_frame_mae=errors)
with ThreadPoolExecutor(3) as pool: records=list(pool.map(run,jobs))
(evidence/'checks.json').write_text(json.dumps(records,indent=2))
print(records,flush=True)
