"""Use the official server with the frozen explicit seed at construction and reset."""
import random
import json, os
import numpy as np
import torch
random.seed(42);np.random.seed(42);torch.manual_seed(42)
import ladder.components.inference.robots.robolab.env_server as server
from texture_identity_fix import apply_texture_identity_fix
task=server.args_cli.task[0] if isinstance(server.args_cli.task,list) else server.args_cli.task
apply_texture_identity_fix(task,os.environ['ROBOLAB_TEXTURE_FIX_REPORT'])
original_create=server.create_env
def seeded_create(*args,**kwargs):
    random.seed(42);np.random.seed(42);torch.manual_seed(42)
    kwargs['seed']=42
    env,cfg=original_create(*args,**kwargs)
    actual=int(env.max_episode_length)
    expected=int(os.environ['PILOT_EXPECTED_STEPS'])
    with open(os.environ['PILOT_RUNTIME_INFO'],'w') as f:
        json.dump({'max_episode_length':actual,'frozen_steps':expected,'matches':actual==expected},f,indent=2)
    assert actual==expected, (actual,expected)
    env.seed(42)
    print('PILOT seed=42; next two native resets are the frozen layout',flush=True)
    return env,cfg
server.create_env=seeded_create
from robolab.core.task import conditionals as cond
from pathlib import Path
runtime=Path(os.environ["PILOT_RUNTIME_INFO"])
run_id=runtime.name.removeprefix("batch-").removesuffix("-runtime.json")
native_path=runtime.parent.parent/"runs"/run_id/"native.jsonl"
observe=server.RobolabServer._get_observations
def instrument(self):
    value=observe(self)
    if self._env is None or self._step_count==0:
        return value
    world=cond.get_world(self._env)
    states=[(k,v) for k,v in world._predicate_state.items() if k.startswith('placed_in_order::')]
    for key,state in states:
        _,container,names=key.split('::')
        objects=names.split(',')
        test=lambda f,*a:bool(f(world,*a,env_id=None)[0].item())
        row={'step':self._step_count,'objects':objects,'container':container,
             'contact':[test(cond.in_contact,o,container) for o in objects],
             'inside':[bool(cond.in_opentop_container(world,o,container,tolerance=.01,env_id=None)[0].item()) for o in objects],
             'detached':[test(cond.gripper_detached,o,'gripper') for o in objects],
             'first_placed':[int(state['first_placed_step'][o][0]) for o in objects],
             'native_result':self._env.get_env_results()[0]}
        with native_path.open('a') as f:
            f.write(json.dumps(row)+'\n')
    return value
server.RobolabServer._get_observations=instrument
server.main()
