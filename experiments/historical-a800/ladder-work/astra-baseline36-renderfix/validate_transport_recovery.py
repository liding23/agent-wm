import datetime,json,pathlib
O=pathlib.Path('/nvme01/dingli/agent-wm/ladder-work/astra-baseline36-renderfix');records=[]
for row in json.loads((O/'runs.json').read_text()):
 f=pathlib.Path(row['result_path']).parent
 calls=[json.loads(x) for x in (f/'astra_calls.jsonl').read_text().splitlines()]
 errors=[c for c in calls if 'error' in c]
 if not errors:continue
 assert all(c['error']=="APIConnectionError('Connection error.')" for c in errors)
 events=[json.loads(x) for x in (f/'decisions.jsonl').read_text().splitlines()]
 retries=[e for e in events if e.get('event')=='model_retry']
 assert len(retries)==len(errors)==3
 step=retries[0]['payload']['step']
 assert all(e['payload']['step']==step for e in retries)
 assert [e['payload']['retry'] for e in retries]==[1,2,3]
 decisions=[e for e in events if e.get('event')=='model_decision']
 indices=[e['payload']['step'] for e in decisions]
 assert indices==list(range(len(indices))) and len(indices)<=300
 assert sum(e['payload']['step']==step for e in decisions)==1
 attempt=next(e for e in events if e.get('event')=='decision_timing' and e['payload']['step']==step and not e['payload'].get('attempt'))
 begin=attempt['elapsed_s']-attempt['payload']['agent_decide_s']
 end=next(e['elapsed_s'] for e in decisions if e['payload']['step']==step)
 trace=[json.loads(x) for x in (f/'execution_trace.jsonl').read_text().splitlines()]
 assert not any(begin<t['elapsed_s']<end for t in trace),'Controls executed during recovery'
 assert [t['step'] for t in trace]==list(range(1,len(trace)+1))
 assert not any(e.get('event')=='model_retry_exhausted' for e in events)
 result=json.loads((f/'result.json').read_text())
 if result['status']=='policy_budget_exhausted':
  assert len(indices)==300
  assert any(e.get('event')=='budget_exhausted' and e['payload']['decisions_used']==300 for e in events)
 records.append(dict(order=row['order'],run_id=row['run_id'],connection_errors=len(errors),native_retry_events=len(retries),
  retried_decision_index=step,accepted_decisions=len(indices),no_duplicate_decisions=True,
  no_controls_during_recovery=True,control_trace_contiguous=True,decision_budget_preserved=True,
  recovery_interval_elapsed_s=[begin,end],successful_responses=sum(bool(c.get('pilot')) for c in calls)))
report=dict(validated_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_passed=True,
 affected_episodes=len(records),failed_request_attempts=sum(r['connection_errors'] for r in records),
 interpretation='Native retry repeated the same pending decision, with no control actions during recovery and no extra accepted decision budget. Wall-clock latency is affected.',records=records)
(O/'transport-recovery-validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
