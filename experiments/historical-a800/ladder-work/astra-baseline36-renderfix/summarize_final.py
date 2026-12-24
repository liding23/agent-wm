import csv,json,pathlib,datetime,collections
O=pathlib.Path('/nvme01/dingli/agent-wm/ladder-work/astra-baseline36-renderfix');rows=json.loads((O/'runs.json').read_text())
results=[]
for row in rows:
 p=pathlib.Path(row['result_path'])
 if not p.exists():continue
 r=json.loads(p.read_text())
 if r.get('success') is None:continue
 if r.get('execution_gpu') is not None:r['physical_gpu']=int(r['execution_gpu'])
 calls=[json.loads(line) for line in (p.parent/'astra_calls.jsonl').read_text().splitlines()]
 results.append({**row,**r,'astra_calls':len(calls),'astra_successful_responses':sum(bool(c.get('pilot')) for c in calls),'transport_errors':sum('error' in c for c in calls)})
groups=collections.defaultdict(list)
for r in results:groups[(r['suite'],r['task'])].append(r)
summary=dict(updated_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),state='completed' if len(results)==36 else 'partial',
 completed=len(results),planned=36,successes=sum(bool(r['success']) for r in results),
 tasks=[dict(suite=s,task=t,completed=len(items),successes=sum(bool(r['success']) for r in items),
            astra_calls=sum(r['astra_calls'] for r in items)) for (s,t),items in groups.items()],
 results=results,excluded_original_robolab=True,
 failure_endings=dict(collections.Counter(r['status'] for r in results if not r['success'])))
(O/'summary.json').write_text(json.dumps(summary,indent=2))
fields=['order','suite','task','repeat','success','status','steps','achieved','subgoals','astra_calls','astra_successful_responses','transport_errors','wall_seconds','physical_gpu','result_path']
with (O/'results.csv').open('w',newline='') as f:
 writer=csv.DictWriter(f,fields,extrasaction='ignore');writer.writeheader();writer.writerows(results)
lines=['# 原始 GPT-Policy / Astra：36 局验证', '',f"状态：{summary['state']}；已完成 {len(results)}/36，成功 {summary['successes']} 局。",'',
 '9 个冻结任务，每个重复 4 次，全部为 A 组。保留 24 局未受影响的结果；RoboLab 12 局采用修复后的原始贴图重新执行。', '',
 '| 环境 | 任务 | 完成 | 成功 | Astra 请求尝试 |','|---|---|---:|---:|---:|']
for t in summary['tasks']:lines.append(f"| {t['suite']} | {t['task']} | {t['completed']}/4 | {t['successes']} | {t['astra_calls']} |")
lines += ['', '失败结束方式（这些是运行状态分类，不等于已经确定失败的因果机制）：', '']
labels={'policy_give_up':'策略主动放弃','policy_completed':'策略声明完成，但环境判定未完成','task_budget_exhausted':'控制步预算耗尽','policy_budget_exhausted':'原始策略的 300 次决策预算耗尽','policy_max_decisions':'策略决策次数达到上限','policy_decision_limit':'策略决策次数达到上限'}
for status,count in summary['failure_endings'].items():lines.append(f"- {labels.get(status,status)}：{count} 局（{status}）。")
lines += ['', '## 渲染修复与口径', '',
 '原贴图文件的零时间戳触发了材质错误复用。同一驱动和模拟器下，将内容完全相同的贴图副本设置为正常时间戳后，三个任务及独立重复均恢复正确外观。原始资产未改动，仅在生成场景中替换贴图引用。',
 '驱动仍为 550.127.08，Isaac Sim 仍为 6.0.0.1。每局初始机器人、夹爪及物体几何状态均与修复前冻结记录按 1e-5 容差核对。预检为三个任务各两次全新环境，不调用 Astra 或世界模型。',
 '旧 RoboLab 结果和中断局保留，但全部排除。任务、布局、步数预算、控制频率及原始策略不变；没有因失败而换任务或调整策略。', '',
 '## 证据边界', '',
 '这是 9 个固定布局任务的 4 次策略重复，不是完整 LADDER 或跨随机布局泛化成绩。原始 GPT-Policy 经本机 Codex 转接调用 gpt-6-astra / medium；转接序列化历史，未严格执行原接口 max_tokens，temperature 未转发，因此不等价于直接模型 API。',
 '失败按环境完成信号判定；模型自述完成不算环境成功。技术错误不计为策略失败。保留结果中已有的退出清理警告详见 audit.json。', '',
 '中、长任务各后三次重复使用独立 GPU 并行运行，并通过新增的三请求并发本机转接调用 Astra。单次请求内容和模型设置不变；在途局未中断。GPU 分配以 execution_gpu 为准，排队与协调启动时间不用于性能比较。', '',
 '重跑中 5 局各出现 3 次 API 连接失败，共 15 次。已逐项核对原始 model_retry 事件：重试发生在同一个待决策步骤，等待期间没有控制动作，没有重复接受决策，也没有增加决策预算。详细证据见 transport-recovery-validation.json。表中的请求尝试包含这些失败请求；逐局 CSV 另列成功响应数和连接错误数。墙钟时间包含重连等待，不用于模型推理性能比较。', '',
 '逐局结果：results.csv；轨迹、视频、调用：runs.json 中 result_path 所在目录；材质与重置验收：material-repair-validation.json；完整性审计：audit.json。']
(O/'REPORT.md').write_text('\n'.join(lines)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='results'}))
