import json,pathlib,subprocess,datetime,hashlib
R=pathlib.Path('/nvme01/dingli/agent-wm/ladder-work/astra-baseline36'); rows=json.loads((R/'runs.json').read_text()); out=[]
mhash=hashlib.sha256((R/'manifest.json').read_bytes()).hexdigest()
for row in rows:
 p=pathlib.Path(row['result_path']);
 if not p.exists():continue
 r=json.loads(p.read_text())
 if r.get('success') is None:continue
 f=p.parent; errors=[];checks={}
 def check(k,v):
  checks[k]=bool(v)
  if not v:errors.append(k)
 trace=[json.loads(l) for l in (f/'execution_trace.jsonl').read_text().splitlines()]
 calls=[json.loads(l) for l in (f/'astra_calls.jsonl').read_text().splitlines()]
 cfg=json.loads((f/'effective_config.json').read_text());reset=json.loads((f/'reset_validation.json').read_text())
 check('group_A',r['group']=='A' and cfg['group']=='A')
 check('trace_complete',len(trace)==r['steps'] and trace[-1]['step']==r['steps'])
 check('success_agrees_with_environment',not r['success'] or trace[-1]['done'] is True)
 check('initial_state_match',reset['paired_state_match'])
 check('reset_image_guard',reset['rgb_mean_absolute_difference']<=reset['rgb_MAE_limit'] and (reset.get('reset_gate_version',1)!=2 or reset['rgb_smoothed_MAE']<=1.0))
 check('direct_astra_only',bool(calls) and all(c['phase']=='direct' and c['pilot']['model_requested']=='gpt-6-astra' and c['pilot']['reasoning_effort']=='medium' for c in calls))
 check('no_world_model_rounds',not (f/'rounds').exists())
 check('manifest_match',row['reused'] or cfg['manifest_sha256']==mhash)
 video=subprocess.run(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,nb_read_frames,duration','-of','json',str(f/'episode.mp4')],text=True,capture_output=True)
 vd=json.loads(video.stdout).get('streams',[]) if video.returncode==0 else []
 check('video_decodes',bool(vd) and int(vd[0].get('nb_read_frames',0))>0)
 check('video_frames_complete',bool(vd) and int(vd[0].get('nb_read_frames',0))==r['steps']+1)
 out.append({'order':row['order'],'run_id':row['run_id'],'passed':not errors,'errors':errors,'checks':checks,'video':vd,'model_calls':len(calls),'reset_validation':reset,'process_exit_code':r.get('process_exit_code'),'cleanup_warning':r.get('cleanup_warning')})
report={'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'completed_checked':len(out),'all_passed':all(r['passed'] for r in out),'manifest_sha256':mhash,'records':out}
(R/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='records'}));print(json.dumps([r for r in out if not r['passed']]))
