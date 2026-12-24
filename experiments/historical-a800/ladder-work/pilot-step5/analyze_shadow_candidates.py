import json,math
from pathlib import Path
root=Path(__file__).resolve().parent;out=root/'offline-shadow-medium-stall'
protocol=json.loads((out/'protocol.json').read_text());rows=[]
for index,name in enumerate(protocol['source_directories']):
    folder=root/'requests'/name
    history=json.loads((folder/'prompt.txt').read_text(encoding='utf-8').split('\n',1)[1])
    content=history[-1]['content'];observation,_=json.JSONDecoder().raw_decode(content)
    candidates,_=json.JSONDecoder().raw_decode(content.split('Candidate tools (indices 0, 1, 2):\n',1)[1])
    origin=observation['state']['tcp_pose_xyzrpy'][:3];items=[]
    for c in candidates:
        item={'name':c['name']};target=c['arguments'].get('target',{})
        pose=target.get('pose_xyzquat',target.get('pose_xyzrpy'))
        if pose is not None:
            item.update(delta_z_mm=(pose[2]-origin[2])*1000,horizontal_delta_mm=math.hypot(pose[0]-origin[0],pose[1]-origin[1])*1000)
        items.append(item)
    row={'state':index,'source':name,'candidates':items,'original_D_index':json.loads((folder/'reply.txt').read_text())['selected_index']}
    for condition in ['C_shadow','D_repeat']:
        file=out/f'{index:02d}-{condition}.json'
        if file.exists():
            selected=json.loads(file.read_text())['reply']['selected_index'];row[condition]={'index':selected,'command':items[selected]}
    rows.append(row)
summary={'states':len(rows),'candidate_commands':sum(len(r['candidates']) for r in rows),
    'move_to_commands':sum(c['name']=='move_to' for r in rows for c in r['candidates']),
    'set_gripper_commands':sum(c['name']=='set_gripper' for r in rows for c in r['candidates']),
    'all_candidates_small_vertical_down_or_hold_states':sum(all(c['name']=='move_to' and -.005*1000<=c['delta_z_mm']<=.001 and c['horizontal_delta_mm']<=1 for c in r['candidates']) for r in rows),
    'definition':'Small vertical target: down by at most 5 mm or hold; horizontal displacement <=1 mm. This post-hoc subset diagnoses the observed stall, not overall proposal quality.',
    'rows':rows}
(out/'candidate_analysis.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
