import pathlib,json,csv,collections,datetime
R=pathlib.Path('/nvme01/dingli/agent-wm/ladder-work/astra-baseline36');rows=json.loads((R/'runs.json').read_text());m=json.loads((R/'manifest.json').read_text());results=[];checks=[]
for row in rows:
 p=pathlib.Path(row['result_path']);record={**row,'status':'pending','success':None}
 if p.exists():
  d=json.loads(p.read_text());record.update(d);folder=p.parent
  assert d['group']=='A'
  calls=[json.loads(l) for l in (folder/'astra_calls.jsonl').read_text().splitlines()] if (folder/'astra_calls.jsonl').exists() else []
  assert all(c.get('phase')=='direct' for c in calls)
  assert not (folder/'rounds').exists(),'Unexpected proposal/review output'
  record['model_calls']=len(calls);record['input_tokens']=sum((c.get('usage') or {}).get('prompt_tokens',0) for c in calls);record['output_tokens']=sum((c.get('usage') or {}).get('completion_tokens',0) for c in calls)
  record['completed_subgoals']=sum(bool(x) for x in (d.get('achieved') or []));record['reset_gate_passed']=json.loads((folder/'reset_validation.json').read_text()).get('paired_state_match',False) if (folder/'reset_validation.json').exists() else False
 results.append(record)
valid=[r for r in results if r['success'] is not None];summary=dict(checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Original GPT-Policy / gpt-6-astra medium, 9 fixed task-layouts x 4 stochastic rollouts, no world model',planned=36,valid=len(valid),successes=sum(r['success'] for r in valid),technical_failures=sum(r['status'] in ['setup_error','runtime_error'] for r in results),rows=results)
summary['archived_technical_attempts']=len(list((R/'technical_attempts').glob('*/run/result.json')))
(R/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
cols=['order','suite','task_id','repeat','run_id','status','success','steps','completed_subgoals','subgoals','wall_seconds','model_calls','input_tokens','output_tokens','reused','result_path']
with (R/'results.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(results)
lines=['# Original Astra: 36-episode baseline','',summary['scope'],'',f"Completed: {len(valid)}/36; success: {summary['successes']}; technical errors: {summary['technical_failures']}.",'','| Suite | Task | Completed | Success |','|---|---|---:|---:|']
for t in m['tasks']:
 rs=[r for r in valid if r['pair_id']==t['pair_id']];lines.append(f"| {t['suite']} | {t['task_id']} | {len(rs)}/4 | {sum(r['success'] for r in rs)}/{len(rs)} |")
lines+=['','The first all1_plate episode is reused from November 7; remaining episodes are executed in this batch. Four repeats share the same reset/layout; these are not 36 distinct tasks. Technical failures are kept separately and may be retried only on the same task/layout.','', 'The native GPT-Policy execution loop and host tools are retained. Local Codex transport serializes history into the request and attaches images; it is not byte-identical to the original Chat Completions transport. The bridge requests gpt-6-astra with medium reasoning, does not forward temperature, and does not enforce max_tokens exactly. No external world-model calls, proposal extensions, or privileged evaluator data enter the policy.']
lines += ['', 'Some SimplerEnv processes exited abnormally during native cleanup after completed scoring and video finalization. These episodes retain their original scores; full execution traces, video frame counts and reset gates are audited in audit.json. Process cleanup warnings and execution provenance are retained separately.']
lines += ['', f"Archived pre-policy technical attempts: {summary['archived_technical_attempts']}. RoboLab uses physical GPU 0, matching its reference preflight. After same-layout renderer noise caused zero-action setup errors, its reset image guard was calibrated to raw RGB MAE <=2 plus Gaussian-radius-1 RGB MAE <=1. Strict physical-state tolerance remains 1e-5. Actual policy images, task settings and scoring are unchanged. The first RoboLab episode passed the original stricter guard. See execution-provenance.json and render-noise-diagnosis.json."]
(R/'REPORT.md').write_text('\n'.join(lines)+'\n')
print(json.dumps({k:summary[k] for k in ['valid','planned','successes','technical_failures']}))
