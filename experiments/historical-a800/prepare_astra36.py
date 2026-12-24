import pathlib,json,hashlib,csv,shutil,datetime
R=pathlib.Path('/nvme01/dingli/agent-wm/ladder-work');O=R/'astra-baseline36';O.mkdir(exist_ok=True)
old=R/'pilot-step4/manifest.json';m=json.loads(old.read_text());m['id']='astra-original-36-20261109';m['frozen_date']='2026-11-09';m['status']='ready';m['parent_manifest_sha256']=hashlib.sha256(old.read_bytes()).hexdigest()
m['groups']={'A':m['groups']['A']};m.pop('wm',None);m['run_contract'].update(scored_episodes=36,groups_per_pair=1,repetitions=4,run_order='task order, then repeats 1..4; reuse previously completed first A episode',world_model_calls=0,layout_rule='Four independent model rollouts from the same fixed reset; not four distinct layouts')
rows=[]
for ti,t in enumerate(m['tasks']):
 for rep in range(1,5):
  reused=ti==0 and rep==1
  rid=t['pair_id']+('__A' if reused else f'__repeat{rep:02d}__A')
  result=(R/'pilot-step5' if reused else O)/'runs'/rid/'result.json'
  rows.append(dict(order=len(rows)+1,run_id=rid,pair_id=t['pair_id'],suite=t['suite'],task_id=t['task_id'],repeat=rep,group='A',result_path=str(result),reused=reused))
manifest=O/'manifest.json'
if manifest.exists():assert json.loads(manifest.read_text())==m,'Existing batch manifest differs'
else:manifest.write_text(json.dumps(m,ensure_ascii=False,indent=2))
p=O/'runs.json'
if p.exists():assert json.loads(p.read_text())==rows
else:p.write_text(json.dumps(rows,indent=2))
with (O/'runs.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
source=(R/'pilot-step5/run_episode.py').read_text();source=source.replace("OUT=ROOT/'pilot-step5'","OUT=ROOT/'astra-baseline36'").replace("(ROOT/'pilot-step4/manifest.json')","(OUT/'manifest.json')").replace("assert group in 'ABCD'","assert group == 'A'\n    assert args.run_id in {r['run_id'] for r in json.loads((OUT/'runs.json').read_text())}")
source=source.replace('from pilot_session import PilotSession','').replace("LadderVlmSession(cfg.session,vlm) if group=='A' else PilotSession(cfg.session,vlm,group,robot,safe_observe,output,phase)",'LadderVlmSession(cfg.session,vlm)')
(O/'run_episode.py').write_text(source)
refs=O/'initial_references'
if not refs.exists():shutil.copytree(R/'pilot-step5/initial_references',refs)
(O/'logs').mkdir(exist_ok=True)
print(json.dumps({'directory':str(O),'planned':len(rows),'reused':sum(r['reused'] for r in rows),'manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest()}))
