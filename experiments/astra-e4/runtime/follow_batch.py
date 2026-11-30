"""Finalize E only; resume diagnosed transport failures, preserving every attempt."""
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import urllib.request

root=Path(__file__).resolve().parent
guard=(root/'follow.lock').open('a')
fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
def save(state, **extra):
    tmp=root/'follow-status.tmp'
    tmp.write_text(json.dumps(dict(state=state,epoch=time.time(),**extra),indent=2))
    tmp.replace(root/'follow-status.json')
def ping():
    try:
        return json.load(urllib.request.urlopen('http://127.0.0.1:19164/', timeout=4))['status']=='ready'
    except (OSError,ValueError):
        return False
retries={}
while True:
    time.sleep(20)
    st=json.loads((root/'batch-progress.json').read_text())
    if st['state']=='running':
        save('running',completed=st['completed'],active=st['active'])
        continue
    if st['state']=='completed':
        subprocess.run([sys.executable,'summarize_e.py','--require-all'],check=True,cwd=root)
        save('verified',completed=4)
        # Release only this cohort's explicitly recorded Cosmos servers.
        for pf in (root/'logs').glob('wm-*.pid'):
            pid=int(pf.read_text())
            proc=Path(f'/proc/{pid}/cmdline')
            if proc.exists() and str(root/'wm_server.py').encode() in proc.read_bytes().split(b'\0'):
                os.kill(pid,signal.SIGTERM)
        break
    if st['state']!='technical_error':
        save(st['state'])
        break
    errors=[r for r in st['results'] if r.get('success') is None]
    if len(errors)!=1:
        save('diagnosis_required',errors=st['errors']);break
    r=errors[0];rid=r['run_id'];reason=str(r.get('error',''))
    # Only repeated service/connectivity failures are automatically retried.
    if not any(t in reason.lower() for t in ('connection error','connection refused','429','timed out','rate limit','vlmunavailable','vlm returned no content')) or retries.get(rid,0)>=2:
        save('diagnosis_required',run=rid,error=reason);break
    retries[rid]=retries.get(rid,0)+1
    save('transport_cooldown',run=rid,error=reason)
    time.sleep(900*retries[rid])
    while not ping():time.sleep(30)
    src=root/'runs'/rid
    archived=root/'technical-attempts'/f'{time.time_ns()}-{rid}'
    archived.parent.mkdir(exist_ok=True)
    src.rename(archived)
    save('restarting',run=rid,archived=str(archived))
    with (root/'logs'/'technical-resume.log').open('a') as log:
        subprocess.run([sys.executable,'-u','run_batch.py'],cwd=root,stdout=log,stderr=subprocess.STDOUT)
