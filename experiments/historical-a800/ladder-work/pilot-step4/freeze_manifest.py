"""Freeze pilot-v1 tasks without running policies or simulators."""
import csv,dataclasses,hashlib,json,re,shutil,subprocess
from pathlib import Path
from ladder.core.databib.config.yaml_util import load_config
from ladder.components.inference.robots.simpler.composition.specs import SPECS as SIMPLER
from ladder.components.inference.robots.robolab.composition.specs import SPECS as ROBOLAB,task_class_name
from ladder.components.inference.robots.robot_arena.composition.registry import COMPOSITION_TASKS as ARENA

WORK=Path('/nvme01/dingli/agent-wm/ladder-work')
REPO=WORK/'ladder'
OUT=WORK/'pilot-step4'
OUT.mkdir(exist_ok=True)
assert not (OUT/'manifest.json').exists(), 'Frozen manifest already exists; do not overwrite'
PIN='8703b9d02bfe5e20b7d544bd5ecd71234586246a'
PLAN_SHA='7a499452e4724c0055296a8738ca4891ec68284768e5a41de0dfca7053521003'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert subprocess.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()==PIN
assert sha(WORK/'pilot-v1-frozen.md')==PLAN_SHA
assert (len(SIMPLER),len(ARENA),len(ROBOLAB))==(54,47,44)

selection=[
 ('simplerenv_long','simpler','all1_plate',1,'single_placement','将胡萝卜放到盘子上'),
 ('simplerenv_long','simpler','split5',5,'split_destinations','将五个物体分别放到盘子或毛巾上'),
 ('simplerenv_long','simpler','relay10e',10,'relay','按顺序在盘子和毛巾间完成十次放置'),
 ('robotarena_long','robot_arena','scene36_1goal',1,'single_placement','将叉子放入平底锅'),
 ('robotarena_long','robot_arena','scene45_except_5',5,'exclude_distractor','将五个目标放到紫布上，排除小罐'),
 ('robotarena_long','robot_arena','scene54_revisit_10',10,'revisit','将同一把勺子在布和锅之间往返十次'),
 ('robolab_long','robolab','comp_plate_1',1,'single_placement','将香蕉放到盘子上'),
 ('robolab_long','robolab','comp_route_5',5,'route_destinations','将五个物体分别放到盘子或箱子中'),
 ('robolab_long','robolab','comp_ordered_bin_10',10,'ordered_placement','按指定顺序将十个物体放入箱子'),
]
registries={'simpler':{s.name:s for s in SIMPLER},'robot_arena':ARENA,'robolab':ROBOLAB}
tasks=[]; configs={}; snapshots={}
for suite,module,task,expected,family,zh in selection:
    spec=registries[module][task]
    count=spec.n_ops if module=='robolab' else len(spec.goals)
    assert count==expected
    official=(REPO/f'scripts/tasks/{suite}.txt').read_text().splitlines()
    assert task in official, (suite,task)
    source=f'ladder/components/inference/models/gpt_policy/configs/{module}/composition/gpt_policy_{module}_composition.yaml'
    config=load_config(REPO/source)['policy_config']
    configs[suite]={'source':source,'host':config['host'],'max_decisions':config['max_decisions'],'cameras':config['cameras']}
    hz=config['host']['control_hz']
    if module=='simpler':
        layout={'id':'episode_0_of_24','episode_id':0,'reset_seed':0,'layout_generator_seed':1234,
                'episode_layouts':24,'n_envs':1,'reset_calls':1,'reset_arguments':{'episode_ids':[0]},
                'note':'Keep 24 generated layouts; evaluate only episode 0.'}
        budget_steps=spec.max_steps; budget_s=budget_steps/hz
        environment={'env_name':task+'-v0','registry_id':task+'-v1','robot':'WidowX'}
    elif module=='robot_arena':
        offsets=[[-.03,-.02],[-.03,.02],[-.01,-.02],[-.01,.02],[.01,-.02],[.01,.02],[.03,-.02],[.03,.02]]
        layout={'id':'official_offset_0','official_grid_index':0,'offset_xy_m':offsets[0],
                'process_seed':42,'genesis_seed':42,'n_envs':8,'active_env_indices':[0],
                'per_env_object_offsets':offsets,'reset_calls':1,
                'inactive_env_policy':'Hold reset pose and gripper; no agent or WM calls; never score or count these slots.',
                'note':'Retain official batched reset path. A one-element offset list is rejected by this source version.'}
        budget_steps=spec.max_episode_steps; budget_s=budget_steps/hz
        environment={'scene_name':spec.scene,'composition_task':task,'robot':'WidowX'}
    else:
        layout={'id':'pilot_seed42_double_reset_env0','process_seed':42,'environment_seed':42,
                'n_envs':1,'num_runs':1,'active_env_indices':[0],'reset_calls':2,
                'reset_contract':['Fresh process per task/group; seed Python, NumPy and Torch to 42 before environment construction.',
                                  'Set environment seed to 42 immediately before the first reset.',
                                  'Call reset twice without reseeding between calls; use the second observation.'],
                'note':'Pilot layout identifier, not an official numbered layout. Verify reset reproducibility before any policy call.'}
        budget_s=spec.episode_length_s; budget_steps=round(budget_s*hz)
        environment={'task_class':task_class_name(task),'task_target':f'ladder/components/inference/robots/robolab/composition/tasks.py::{task_class_name(task)}','robot':'Franka'}
    tasks.append({'pair_id':f'{suite}__{task}__{layout["id"]}','suite':suite,'task_id':task,
                  'length':{1:'short',5:'medium',10:'long'}[expected],'subgoals':count,'family':family,
                  'description_zh':zh,'instruction':spec.instruction,'environment':environment,'layout':layout,
                  'budget':{'control_hz':hz,'control_steps':budget_steps,'simulation_seconds':budget_s,
                            'max_tool_steps':config['host']['max_steps_per_segment'],'max_decisions':config['max_decisions']},
                  'reset_runtime_validation':'pending_before_step5', 'prior_task_used_for_tuning':False})
    snapshots[f'{suite}/{task}']=dataclasses.asdict(spec)

manifest={'schema_version':1,'id':'ladder-pilot-v1-step4','frozen_date':'2026-11-05','status':'frozen_not_executed',
 'plan_sha256':PLAN_SHA,'ladder_commit':PIN,'gpt_policy_commit':'ae455319966b45acd8795949e0ea9f6f1c64aa6e',
 'selection_rule':'One task with 1, 5, 10 subgoals per suite. Purposive family coverage, not a random or representative sample. No task replacement based on results.',
 'excluded_debug_task':'simplerenv_long/all2_plate',
 'groups':{'A':{'mode':'original_gpt_policy','K':None,'L':None},'B':{'mode':'top_proposal','K':3,'L':1},
           'C':{'mode':'review_without_wm','K':3,'L':1},'D':{'mode':'review_with_wm','K':3,'L':1}},
 'agent':{'model':'gpt-6-astra','transport':'existing local Codex bridge','reasoning_effort':'medium',
          'sampling_seed':None,'seed_note':'Codex bridge does not expose a reproducible model sampling seed; record model and each raw response.'},
 'wm':{'checkpoint':'Cosmos-Predict2.5-2B/robot/action-cond/38c6c645-7d41-4560-8eeb-6f4ddc0e6574_ema_bf16.pt',
       'repo_commit':'a2c298b0a3df3778b973fe65e9e58877b292d8a7','guidance':0,'seed':0,'denoising_steps':35,
       'resolution_hw':[256,320],'frames_per_chunk':13,'actions_per_chunk':12,'action_hz':5,
       'samples_per_candidate':1,'tool_horizon':1,'long_tool_rule':'Chain 12-action chunks; condition subsequent chunks on predicted final frames only.',
       'image_resize':'direct resize','coordinate_adapter_sha256':sha(Path('/nvme01/dingli/agent-wm/cosmos25-work/ladder_cosmos_adapter.py')),
       'runtime_verified_suites':['simplerenv_long'],'unvalidated_suites':['robotarena_long','robolab_long']},
 'run_contract':{'scored_episodes':36,'unique_task_layout_pairs':9,'groups_per_pair':4,'repetitions':1,
                 'parallel_active_episodes':1,'run_order':'suite order in tasks; short to long; rotate A/B/C/D by pair index',
                 'fresh_environment_per_group':True,'terminate_on_official_success':True,
                 'privileged_observations_to_agent':False,'actual_future_to_wm':False,
                 'initial_state_gate':'Before any policy call, capture reset RGB, robot state and evaluator-only object poses. Match all four groups to the reference; record renderer noise separately. Mismatch is a setup error, not task failure.',
                 'do_not_auto_expand':True,'technical_failures':'Log separately; retry same task/layout only; never replace a task.'},
 'host_configs':configs,'tasks':tasks}
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
(OUT/'selected_specs_evaluator_only.json').write_text(json.dumps(snapshots,ensure_ascii=False,indent=2)+'\n')
rows=[]
for i,t in enumerate(tasks):
    groups='ABCD'[i%4:]+'ABCD'[:i%4]
    for group in groups:
        rows.append({'order':len(rows)+1,'run_id':t['pair_id']+'__'+group,'pair_id':t['pair_id'],
                     'suite':t['suite'],'task_id':t['task_id'],'subgoals':t['subgoals'],'layout_id':t['layout']['id'],
                     'seed':t['layout'].get('reset_seed',t['layout'].get('process_seed')),'group':group,
                     'K':'' if group=='A' else 3,'L':'' if group=='A' else 1,'control_step_budget':t['budget']['control_steps'],
                     'status':'not_started'})
with (OUT/'runs.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
with (OUT/'tasks.csv').open('w',newline='',encoding='utf-8-sig') as f:
    flat=[{'suite':t['suite'],'task_id':t['task_id'],'subgoals':t['subgoals'],'family':t['family'],
           'layout_id':t['layout']['id'],'control_steps':t['budget']['control_steps'],'description_zh':t['description_zh']} for t in tasks]
    w=csv.DictWriter(f,fieldnames=list(flat[0]));w.writeheader();w.writerows(flat)
assert len(rows)==36 and len({r['run_id'] for r in rows})==36
for t in tasks:
    assert {r['group'] for r in rows if r['pair_id']==t['pair_id']}==set('ABCD')

# Archive the exact source definitions used by the static checks.
paths=['TASKS.md','EVALUATION.md']
paths += [f'scripts/tasks/{s}.txt' for s in ('simplerenv_long','robotarena_long','robolab_long')]
paths += [str(p.relative_to(REPO)) for module in ('simpler','robot_arena','robolab')
          for p in (REPO/f'ladder/components/inference/robots/{module}/composition').glob('*.py')]
paths += [c['source'] for c in configs.values()]
paths += ['ladder/components/inference/robots/simpler/simpler_env.py',
          'ladder/components/inference/robots/robot_arena/robot_arena_env.py',
          'ladder/components/inference/robots/robot_arena/robot_arena_server.py',
          'ladder/components/inference/robots/robot_arena/configs/widowx_composition_k8.yaml',
          'ladder/components/inference/robots/robolab/env_server.py']
hashes={}
for relative in paths:
    source=REPO/relative;dest=OUT/'sources'/relative;dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source,dest);hashes[relative]=sha(source)
(OUT/'source_hashes.json').write_text(json.dumps(hashes,indent=2)+'\n')
checks={'task_registry_counts':{'simplerenv_long':len(SIMPLER),'robotarena_long':len(ARENA),'robolab_long':len(ROBOLAB)},
        'selected_tasks_exist':True,'subgoal_counts_match':True,'official_task_lists_match':True,
        'unique_pairs':9,'unique_runs':36,'four_groups_per_pair':True,'fixed_plan_hash_match':True,
        'static_only':True,'simulator_resets_performed':0,'policy_calls':0,'wm_calls':0,
        'runtime_checks_pending':['initial-state reproducibility on selected layouts','RobotArena inactive-slot runner','RoboLab explicit reset seed hook','WM adaptation for RobotArena and RoboLab']}
(OUT/'validation.json').write_text(json.dumps(checks,indent=2)+'\n')
shutil.copy2(WORK/'pilot-v1-frozen.md',OUT/'plan-pilot-v1.md')
shutil.copy2(Path(__file__),OUT/'freeze_manifest.py')
frozen=['manifest.json','tasks.csv','runs.csv','selected_specs_evaluator_only.json','source_hashes.json','plan-pilot-v1.md','freeze_manifest.py']
(OUT/'SHA256SUMS').write_text(''.join(f'{sha(OUT/p)}  {p}\n' for p in frozen))
print(json.dumps(checks,indent=2))
for t in tasks:print(t['suite'],t['task_id'],t['subgoals'],t['budget'])
