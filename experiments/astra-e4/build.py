"""Materialize the E-only runner from the archived B/C/D harness."""
import json
import sys
from pathlib import Path
import shutil

source, dest = map(Path, sys.argv[1:3])
dest.mkdir(parents=True, exist_ok=True)
base = Path('/nvme01/dingli/agent-wm/ladder-work/pilot-step5')
cohort = 'astra-e4-20261127'
def write(name, text):
    compile(text, name, 'exec')
    (dest/name).write_text(text)

s = (source/'pilot_session.parallel.py').read_text()
start = s.index("PROPOSE=")
s = s[:start] + '''PROPOSE = """Normally choose ONE executable tool using the normal single-tool JSON. If you are unsure which of several physical actions to take AND seeing their predicted visual consequences would help you choose, instead return {"candidates":[...]} with exactly THREE ranked executable alternatives for the NEXT single physical tool call. Use only move_to, move_eef_chunk or set_gripper in that array. For sensing or termination return one normal tool. You decide whether to request predictions. Do not return prose."""
''' + s[s.index('REVIEW=', start):]
s = s.replace("if d['name'] not in ('locate_point','done','give_up'):raise ValueError('Physical actions require three candidates')","if d['name'] not in ('locate_point','done','give_up','move_to','move_eef_chunk','set_gripper'):raise ValueError('Unknown tool')")
s = s.replace("'sensing_or_terminal':len(candidates)==1", "'sensing_or_terminal':candidates[0]['name'] in ('locate_point','done','give_up'), 'route':'wm' if len(candidates)==3 else 'direct'")
s = s.replace("and self.group in ('C','D')", "and self.group == 'E'").replace("if self.group=='D':","if self.group=='E':")
s = s[:s.index('                endpoints=')] + '''                endpoints=[f'http://127.0.0.1:{p}/predict' for p in (19166,19176,19186)]
                offset=0
''' + s[s.index('                jobs=[]'):]
write('pilot_session.py', s)
s=(source/'run_episode.py').read_text().replace('astra-long-failures-bcd-20261111',cohort).replace("assert group in ('B','C','D')","assert group == 'E'").replace('18764','19164').replace("'bridge_concurrency_limit':3","'bridge_concurrency_limit':1")
s=s.replace('assert not (output/\'result.json\').exists()', "assert not (output/'decisions.jsonl').exists() and not (output/'result.json').exists()")
write('run_episode.py',s)
s=(source/'run_batch.py').read_text().replace('astra-long-failures-bcd-20261111',cohort).replace('port=18900+gpu','port=19100+gpu').replace("row['group']=='D'","row['group']=='E'")
a=s.index(' if args.preflight:\n  tasks=[]');b=s.index(' with concurrent.futures',a)
s=s[:a]+''' q=queue.Queue()
 selected=sorted(rows,key=lambda r:(r['repeat'],r['task_id']!='scene54_revisit_10'))
 for row in selected:
  if not args.preflight or row['repeat']==1:q.put(row)
 if not args.preflight:
  assert json.loads((O/'preflight-progress.json').read_text())['state']=='completed'
 tasks=[(0,19166,q)]
'''+s[b:]
s=s.replace('planned=27','planned=len(rows)')
write('run_batch.py',s.replace("final['completed']==27","final['completed']==4"))
rows=[]
for r in json.loads((source/'runs.json').read_text()):
    if r['group']=='D' and r['repeat']<=2 and r['task_id'] in ('scene54_revisit_10','comp_ordered_bin_10'):
        row=dict(r,group='E',run_id=r['run_id'][:-1]+'E')
        row['result_path']=str(base/cohort/'runs'/row['run_id']/'result.json')
        rows.append(row)
assert len(rows)==4
(dest/'runs.json').write_text(json.dumps(rows,indent=2))
for name in ('manifest.json','texture_identity_fix.py','robolab_server.py'):
    shutil.copyfile(source/name,dest/name)
s=(source/'wm_server.py').read_text()
s=s.replace("print(json.dumps(validation),flush=True)","print(json.dumps(validation),flush=True)")
a=s.index("(Path(os.environ['WM_VALIDATION_PATH']))")
s=s[:a]+'''from token_parallel import install
counts=install(engine.model.net)
multi=generate(im,plan['actions'])
delta=np.abs(multi.astype('float32')-cached.astype('float32')) if 'cached' in globals() else np.abs(multi.astype('float32')-reference_video.astype('float32'))
validation.update(gpu_ids=os.environ['CUDA_VISIBLE_DEVICES'],tokens_by_device=counts.copy(),parallel_reference_mae=float(delta.mean()))
assert min(counts)>0 and delta.mean()<=2.0,validation
'''+s[a:]
s=s.replace('del cached,uncached;gc.collect()', 'reference_video=cached;del cached,uncached;gc.collect()').replace("np.abs(multi.astype('float32')-cached.astype('float32')) if 'cached' in globals() else ", "")
s=s.replace("'inference_s':sum(timings)", "'gpu_ids':os.environ['CUDA_VISIBLE_DEVICES'],'tokens_by_device_cumulative':counts.copy(),'inference_s':sum(timings)")
s=s.replace('started=time.monotonic()', 'from offline_weights import install as install_offline_weights\ninstall_offline_weights()\nstarted=time.monotonic()',1)
write('wm_server.py',s)
shutil.copyfile(Path(__file__).parent/'runtime/offline_weights.py',dest/'offline_weights.py')
shutil.copyfile(Path(__file__).parent/'runtime/token_parallel.py',dest/'token_parallel.py')
