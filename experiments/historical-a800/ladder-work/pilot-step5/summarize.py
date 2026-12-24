import csv,json,statistics
import numpy as np
from pathlib import Path
root=Path('/nvme01/dingli/agent-wm/ladder-work/pilot-step5')
gpu_samples=[]
if (root/'gpu_system_samples.jsonl').exists():
    for line in (root/'gpu_system_samples.jsonl').read_text().splitlines():
        try:gpu_samples.append(json.loads(line))
        except json.JSONDecodeError:pass
gpu_samples.sort(key=lambda s:s['unix_time'])
rows=[]
for p in sorted((root/'runs').glob('*/result.json')):
    r=json.loads(p.read_text());folder=p.parent
    calls=[json.loads(s) for s in (folder/'astra_calls.jsonl').read_text().splitlines()] if (folder/'astra_calls.jsonl').exists() else []
    good=[c for c in calls if 'error' not in c]
    wm=[json.loads(q.read_text()) for q in folder.glob('rounds/*/candidate-*/wm_result.json')]
    rounds=[json.loads(q.read_text()) for q in folder.glob('rounds/*/decision.json')]
    events=[json.loads(s) for s in (folder/'decisions.jsonl').read_text().splitlines()] if (folder/'decisions.jsonl').exists() else []
    tool_events=[e['payload'] for e in events if e['event']=='tool_timing']
    decisions=[e['payload']['decision'] for e in events if e['event']=='model_decision']
    observations={e['decision']:json.loads(e['text']) for e in events if e['event']=='observation'}
    small_descents=0
    for event in events:
        if event['event']!='model_decision':continue
        payload=event['payload'];decision=payload['decision']
        if decision['name']!='move_to':continue
        target=decision['arguments'].get('target',{})
        pose=target.get('pose_xyzquat',target.get('pose_xyzrpy'))
        if pose is None:continue
        origin=observations[payload['step']]['state']['tcp_pose_xyzrpy'][:3]
        delta=np.asarray(pose[:3])-np.asarray(origin)
        if 0<-delta[2]<=.005 and np.linalg.norm(delta[:2])<=.001:small_descents+=1
    def tokens(key):return sum((c.get('pilot') or {}).get('usage',{}).get(key,0) for c in good)
    r.update(astra_requests=len(calls),astra_failed_requests=len(calls)-len(good),input_tokens=tokens('input_tokens'),
        cached_input_tokens=tokens('cached_input_tokens'),output_tokens=tokens('output_tokens'),reasoning_output_tokens=tokens('reasoning_output_tokens'),
        astra_request_s=sum(c['seconds'] for c in calls),wm_requests=len(wm),wm_frames=sum(c['frames'] for c in wm),
        wm_inference_s=sum(c['inference_s'] for c in wm),wm_request_s=sum(c['total_s'] for c in wm),
        proposal_s=sum(c['proposal_s'] for c in rounds),review_s=sum(c['review_s'] for c in rounds),
        evaluated_rounds=len(rounds),wm_peak_allocated_GiB=max([c['peak_allocated_GiB'] for c in wm],default=0))
    physical=[c for c in rounds if not c['sensing_or_terminal']]
    r.update(subgoal_progress=sum(r['achieved'])/len(r['achieved']) if r.get('achieved') else None,
        tool_calls=len(decisions),physical_tool_calls=sum(d['name'] in ('move_to','move_eef_chunk','set_gripper') for d in decisions),
        tool_seconds=sum(e['execute_s'] for e in tool_events),physical_candidate_rounds=len(physical),
        non_top_selection_count=sum(c['selected_index']!=0 for c in physical),
        non_top_selection_note='Compared with proposal rank 0; not a paired C-versus-D decision-change rate.',
        wm_chunks=sum(c['chunks'] for c in wm),
        proposal_format_repairs=sum(1 for q in folder.glob('rounds/*/proposal-*.json') if q.stem!='proposal-0'),
        review_format_repairs=sum(1 for q in folder.glob('rounds/*/review-*.json') if q.stem!='review-0'))
    r.update(small_vertical_descent_requests=small_descents,
        small_descent_definition='Post-hoc behavior description: move_to target is 0-5 mm below the current observed TCP, with horizontal displacement <=1 mm. Not all such commands are unnecessary.')
    for name in ('proposal_s','wm_s','review_s'):
        samples=[c[name] for c in rounds if c[name]>0]
        r[name+'_p50']=float(np.percentile(samples,50)) if samples else None
        r[name+'_p95']=float(np.percentile(samples,95)) if samples else None
    r['timing_limitations']='Request time includes transport and service wait. Environment step time includes physics, rendering and RPC; these are not separately measured.'
    end=r.get('ended_unix',p.stat().st_mtime);start=r.get('started_unix',end-r['wall_seconds'])
    observed=[s for s in gpu_samples if start<=s['unix_time']<=end]
    coverage=energy=0.
    for a,b in zip(observed,observed[1:]):
        dt=b['unix_time']-a['unix_time']
        if 0<dt<=3:coverage+=dt;energy+=(a['power_W']+b['power_W'])/2*dt/3600
    r.update(gpu_sample_coverage_fraction=coverage/r['wall_seconds'],
        system_gpu_peak_observed_MiB=max([s['memory_MiB'] for s in observed],default=None),
        observed_gpu_energy_Wh=energy if observed else None,
        time_window_source='explicit timestamps' if 'started_unix' in r else 'original server result mtime minus duration',
        gpu_measurement_note='System GPU samples only; energy covers observed intervals, not whole-machine energy. Missing intervals are not extrapolated.')
    rows.append(r)
technical=[json.loads(p.read_text()) for p in (root/'technical_attempts').glob('*/result.json')]
summary={'completed_scored_episodes':sum(r['success'] is not None for r in rows),'planned':36,'technical_attempts':technical,
         'unresolved_technical_runs':[r['run_id'] for r in rows if r['success'] is None],
         'gpu_context_note':'Short A/B lack GPU samples. Short C system peak includes a separate WM diagnostic and is not attributable to C alone.','results':rows}
(root/'results_summary.json').write_text(json.dumps(summary,indent=2))
if rows:
    keys=['run_id','suite','task','group','status','success','steps','subgoals','wall_seconds','environment_step_seconds','astra_requests','astra_failed_requests',
          'input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens','astra_request_s','wm_requests','wm_frames','wm_inference_s','wm_request_s','proposal_s','review_s','wm_peak_allocated_GiB',
          'subgoal_progress','tool_calls','physical_tool_calls','tool_seconds','physical_candidate_rounds','non_top_selection_count','wm_chunks','proposal_format_repairs','review_format_repairs',
          'proposal_s_p50','proposal_s_p95','wm_s_p50','wm_s_p95','review_s_p50','review_s_p95',
          'gpu_sample_coverage_fraction','system_gpu_peak_observed_MiB','observed_gpu_energy_Wh','time_window_source','small_vertical_descent_requests']
    with (root/'results.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(rows)
print(json.dumps({'completed':summary['completed_scored_episodes'],'planned':36,'technical_attempts':len(technical),
                  'rows':[{'task':r['task'],'group':r['group'],'status':r['status'],'steps':r['steps'],'wall_s':round(r['wall_seconds'],1),'wm_calls':r['wm_requests']} for r in rows]},indent=2))
