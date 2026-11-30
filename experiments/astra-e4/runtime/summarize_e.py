"""Export results and verify end-to-end routing, video and trace coverage."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

out=Path(__file__).resolve().parent
manifest=json.loads((out/'runs.json').read_text())
rows=[]
for spec in manifest:
    p=out/'runs'/spec['run_id']
    if not (p/'result.json').is_file():
        continue
    r=json.loads((p/'result.json').read_text())
    if r.get('success') is None:
        continue
    rounds=[(f.parent,json.loads(f.read_text())) for f in sorted(p.glob('rounds/*/decision.json'))]
    assert rounds
    direct=0
    times=[]
    for folder,record in rounds:
        if record['route']=='direct':
            assert len(record['candidates'])==1 and record['selected_index']==0
            assert not list(folder.glob('candidate-*/wm_result.json'))
            direct+=1
        else:
            assert record['route']=='wm' and len(record['candidates'])==3
            ids=[]
            for i in range(3):
                w=json.loads((folder/f'candidate-{i}/wm_result.json').read_text())
                ids+=w['gpu_ids'].split(',')
                assert w['status']=='completed' and min(w['tokens_by_device_cumulative'])>0
            assert sorted(ids)==list('01234567')
            times.append(record['wm_s'])
    assert len(times)*3==r['world_model_calls']
    trace=[json.loads(l) for l in (p/'execution_trace.jsonl').read_text().splitlines()]
    assert len(trace)==r['steps'] and all(x['step']==i+1 for i,x in enumerate(trace))
    video=p/'episode.mp4'
    frames=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(video)],text=True).strip())
    assert frames==r['steps']+1
    rows.append(dict(run_id=spec['run_id'],task=spec['task_id'],repeat=spec['repeat'],success=r['success'],status=r['status'],
                     achieved=r['achieved'],control_steps=r['steps'],direct_rounds=direct,wm_rounds=len(times),wm_predictions=len(times)*3,
                     wm_wall_s=sum(times),episode_wall_s=r['wall_seconds'],video_sha256=hashlib.sha256(video.read_bytes()).hexdigest()))
(out/'verified-results.json').write_text(json.dumps(rows,indent=2))
print(f'{len(rows)}/4 valid episodes verified')
if '--require-all' in sys.argv and len(rows)!=4:sys.exit(1)
