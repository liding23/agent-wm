import json
from pathlib import Path
root=Path(__file__).resolve().parent;rows=[]
def clean(x):
    if isinstance(x,dict):return {k:clean(v) for k,v in x.items() if k!='note' and not k.startswith('_')}
    if isinstance(x,list):return [clean(v) for v in x]
    return x
for folder in sorted((root/'runs').iterdir()):
    if not (folder/'result.json').exists():continue
    counts=[]
    for p in sorted(folder.glob('rounds/*/decision.json')):
        r=json.loads(p.read_text())
        if len(r['candidates'])!=3:continue
        unique=len({json.dumps(clean(c),sort_keys=True) for c in r['candidates']})
        counts.append({'round':p.parent.name,'unique_command_count':unique})
    if counts:rows.append({'run_id':folder.name,'physical_rounds':len(counts),'rounds_with_duplicate_commands':sum(c['unique_command_count']<3 for c in counts),'rounds':counts})
report={'scope':'Exact tool and argument equality after removing note and internal wire fields. Distinct commands do not imply distinct outcomes.','runs':rows}
(root/'candidate_diversity.json').write_text(json.dumps(report,indent=2))
print(json.dumps([{k:v for k,v in r.items() if k!='rounds'} for r in rows],indent=2))
