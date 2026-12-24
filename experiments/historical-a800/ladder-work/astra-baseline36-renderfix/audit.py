import json,pathlib,subprocess,datetime,hashlib
R=pathlib.Path('/nvme01/dingli/agent-wm/ladder-work/astra-baseline36-renderfix'); rows=json.loads((R/'runs.json').read_text()); out=[]
mhash=hashlib.sha256((R/'manifest.json').read_bytes()).hexdigest()
manifest=json.loads((R/'manifest.json').read_text())
recovery=json.loads((R/'transport-recovery-validation.json').read_text())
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
 task=next(t for t in manifest['tasks'] if t['pair_id']==row['pair_id'])
 check('record_identity_matches',r['run_id']==row['run_id'] and r['task']==row['task_id'])
 check('frozen_control_budget',r['official_budget_steps']==task['budget']['control_steps'] and r['simulation_hz']==task['budget']['control_hz'] and r['steps']<=task['budget']['control_steps'])
 check('group_A',r['group']=='A' and cfg['group']=='A')
 check('trace_complete',len(trace)==r['steps'] and (not trace or trace[-1]['step']==r['steps']))
 check('success_agrees_with_environment',not r['success'] or bool(trace) and trace[-1]['done'] is True)
 check('initial_state_match',reset['paired_state_match'])
 check('reset_image_guard',reset['rgb_mean_absolute_difference']<=reset['rgb_MAE_limit'] and (reset.get('reset_gate_version',1)!=2 or reset['rgb_smoothed_MAE']<=1.0))
 responses=[c for c in calls if c.get('pilot')]
 errors=[c for c in calls if 'error' in c]
 check('direct_astra_only',bool(responses) and all(c['phase']=='direct' for c in calls) and all(c['pilot']['model_requested']=='gpt-6-astra' and c['pilot']['reasoning_effort']=='medium' for c in responses))
 check('all_call_attempts_accounted_for',len(responses)+len(errors)==len(calls))
 if errors:check('native_transport_recovery_validated',recovery['all_passed'] and any(x['run_id']==row['run_id'] and x['connection_errors']==len(errors) for x in recovery['records']))
 check('no_world_model_rounds',not (f/'rounds').exists())
 check('manifest_match',row['reused'] or cfg['manifest_sha256']==mhash)
 if row['suite']=='robolab_long':
  geometry=json.loads((f/'original_geometry_validation.json').read_text())
  materials=json.loads(pathlib.Path(r.get('texture_fix_report') or (R/'logs'/('batch-'+row['run_id']+'-textures.json'))).read_text())
  check('original_geometry_retained',geometry['matches_original_pre_repair'] and geometry['absolute_tolerance']==1e-5)
  check('texture_bytes_unchanged',bool(materials['changes']) and all(hashlib.sha256(pathlib.Path(c['original']).read_bytes()).hexdigest()==c['sha256']==hashlib.sha256(pathlib.Path(c['copy']).read_bytes()).hexdigest() for c in materials['changes']))
  check('texture_positive_timestamps',all(pathlib.Path(c['copy']).stat().st_mtime_ns>0 for c in materials['changes']))
  check('scored_only_repaired_episode',r.get('render_repair')=='texture_identity_fix_v1' and r.get('world_model_calls')==0)
 video=subprocess.run(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,nb_read_frames,duration','-of','json',str(f/'episode.mp4')],text=True,capture_output=True)
 vd=json.loads(video.stdout).get('streams',[]) if video.returncode==0 else []
 check('video_decodes',bool(vd) and int(vd[0].get('nb_read_frames',0))>0)
 check('video_frames_complete',bool(vd) and int(vd[0].get('nb_read_frames',0))==r['steps']+1)
 out.append({'order':row['order'],'run_id':row['run_id'],'passed':all(checks.values()),'errors':[k for k,v in checks.items() if not v],'checks':checks,'video':vd,'model_calls':len(calls),'model_responses':len(responses),'transport_error_attempts':sum('error' in c for c in calls),'reset_validation':reset,'process_exit_code':r.get('process_exit_code'),'cleanup_warning':r.get('cleanup_warning')})
report={'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'completed_checked':len(out),'all_passed':all(r['passed'] for r in out),'manifest_sha256':mhash,'records':out}
(R/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='records'}));print(json.dumps([r for r in out if not r['passed']]))
