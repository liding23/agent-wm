"""Mirror progress and finalized artifacts for the four-run E cohort."""
import json
import os
from pathlib import Path
import subprocess
import time

root=Path(__file__).resolve().parents[2]/'outputs/astra-e4'
root.mkdir(parents=True,exist_ok=True)
host = os.getenv('AGENT_WM_SSH_HOST', 'a800-tr1')
project_root = Path(os.getenv('AGENT_WM_REMOTE_ROOT', '/share/liujun/dingli/agent-wm'))
remote = project_root / 'ladder-work/pilot-step5/astra-e4-20261127'
def fetch(src,dst):
    subprocess.run(['rsync','-az','--partial','-e','ssh -o ConnectTimeout=12 -o ServerAliveInterval=15',
                    f'{host}:{remote}/{src}',str(dst)],check=True,timeout=240)
def atomic(path,text):
    tmp=path.with_suffix('.new')
    tmp.write_text(text);tmp.replace(path)
def once():
    fetch('batch-progress.json',root/'batch-progress.json')
    st=json.loads((root/'batch-progress.json').read_text())
    for row in st['results']:
        if row.get('success') is None:continue
        d=root/row['run_id'];d.mkdir(exist_ok=True)
        if not (d/'download.complete').exists():
            for name in ('result.json','episode.mp4','execution_trace.jsonl','decisions.jsonl','astra_calls.jsonl','reset_validation.json','effective_config.json'):
                fetch('runs/'+row['run_id']+'/'+name,d/name)
            (d/'download.complete').touch()
    active=[]
    for item in st['active'].values():
        rid=item['run_id'];active.append(rid)
        if item['stage']=='policy':
            try:fetch(f'runs/{rid}/progress.json',root/'current-progress.json')
            except subprocess.CalledProcessError:pass
    extra=''
    if active and (root/'current-progress.json').exists():
        pr=json.loads((root/'current-progress.json').read_text())
        if pr.get('task') in active[0]:
            extra=f"；最近一次记录为控制步 {pr['step']}"
    lines=['简化 E 组实验','',f"有效结果 {st['completed']}/4，状态 {st['state']}",'当前局 '+(', '.join(active) or '无')+extra]
    if st['state']=='completed':
        fetch('verified-results.json',root/'verified-results.json')
        verified=json.loads((root/'verified-results.json').read_text())
        import hashlib
        for x in verified:
            assert hashlib.sha256((root/x['run_id']/'episode.mp4').read_bytes()).hexdigest()==x['video_sha256']
            lines.extend(['',x['run_id'],f"成功 {x['success']}；物体/放置达标 {sum(x['achieved'])}/10；直接决策 {x['direct_rounds']}，主动预测轮 {x['wm_rounds']}；WM 候选预测 {x['wm_predictions']}；预测等待 {x['wm_wall_s']:.1f} 秒。"])
        assert len(verified)==4
    atomic(root/'实验进度.txt','\n'.join(lines)+'\n')
    return st['state']=='completed'
if __name__=='__main__':
    while True:
        try:
            if once():break
        except (subprocess.SubprocessError,OSError,ValueError) as error:print(type(error).__name__,str(error),flush=True)
        time.sleep(45)
