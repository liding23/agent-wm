"""Exercise direct and requested routes on archived real tool and prediction inputs."""
from pathlib import Path
from types import SimpleNamespace
import json
from unittest.mock import patch
import imageio.v2 as iio
import pilot_session as ps
root=Path(__file__).resolve().parent
old=root.parent/'astra-long-failures-bcd-20261111'
src=next((old/'runs').glob('robotarena_long__scene54*01__D'))/'rounds/001'
dec=json.loads((src/'decision.json').read_text())
wire=[a['_wire'] for a in dec['candidates']]
image=iio.imread(src/'candidate-0/initial.png')
sample=SimpleNamespace(observation='development replay',images={})
test=root/'validation/route-replay'
test.mkdir(exist_ok=False)
s=object.__new__(ps.PilotSession)
s.round=0;s.output=test;s.group='E';s.phase={};s._messages=lambda c:[{'role':'system','content':''},{'role':'user','content':c}]
s._parse=lambda item:item
s._remember=lambda *a:None
s._call=lambda msgs,kind,folder,parse:parse(wire[0] if s.round==1 else ({'candidates':wire} if kind=='proposal' else {'selected_index':2}))
s.observe=lambda:SimpleNamespace(images={'main':image})
s.robot=SimpleNamespace(config=None,_flange_to_tool=None,_gripper=None,_commanded=None)
plans=iter([json.loads((src/f'candidate-{i}/wm_input.json').read_text()) for i in range(3)])
def replay(url,json,timeout):
    idx=int(Path(json['case']).name[-1])
    result=__import__('json').loads((root/f'validation/spoon-fork/candidate-{idx}/wm_result.json').read_text())
    return SimpleNamespace(raise_for_status=lambda:None,json=lambda:result)
with patch.object(ps,'plan_tool',side_effect=lambda *args:next(plans)),patch.object(ps.requests,'post',side_effect=replay) as sends:
    assert s.decide(sample)==wire[0] and sends.call_count==0
    assert s.decide(sample)==wire[2] and sends.call_count==3
print('Direct action: zero WM calls. Requested comparison: three inputs, selected action 2 unchanged.')
