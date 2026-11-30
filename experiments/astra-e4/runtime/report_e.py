"""Describe measured E traces and paired B/C/D performance, after verification."""
from pathlib import Path
import json

def make_report(root,rows):
    ref={('scene54_revisit_10',1):[4,6,2,3],('scene54_revisit_10',2):[7,None,None,None],
         ('comp_ordered_bin_10',1):[5,1,1,3],('comp_ordered_bin_10',2):[8,5,1,2]}
    out=['简化 E：两道任务各两局','']
    for task in ('scene54_revisit_10','comp_ordered_bin_10'):
        selected=sorted((r for r in rows if r['task']==task),key=lambda r:r['repeat'])
        out.append(f"{task}：成功 {sum(r['success'] for r in selected)}/{len(selected)}")
        for r in selected:
            d=root/r['run_id'];data=json.loads((d/'result.json').read_text())
            labels=(['放布上','放锅里']*5 if task.startswith('scene') else ['南瓜','洋葱','青柠','牛油果','柠檬','石榴','荔枝','香蕉','橙子1','橙子2'])
            tr=[json.loads(l) for l in (d/'execution_trace.jsonl').open()]
            milestones=[]
            for i,label in enumerate(labels):
                step=next((x['step'] for x in tr if x['achieved'][i]),None)
                if step is not None:
                    sec=int(step/data['simulation_hz'])
                    milestones.append(f'{i+1}.{label} {sec//60:02}:{sec%60:02}')
            scores=ref[(task,r['repeat'])]+[sum(r['achieved'])]
            out.extend([f"  第{r['repeat']}局，{r['status']}；同编号 A/B/C/D/E 达标数："+' / '.join('无有效结果' if x is None else str(x) for x in scores),
                        '  首次达标的视频时间：'+('、'.join(milestones) or '无'),
                        f"  直接决策 {r['direct_rounds']} 次，主动预测 {r['wm_rounds']} 轮，候选预测 {r['wm_predictions']} 次，WM 环节 {r['wm_wall_s']:.0f} 秒，整局 {r['episode_wall_s']/60:.1f} 分钟。",
                        f"  录像：{d/'episode.mp4'}"])
            routes=sorted(d.glob('rounds/*/decision.json'))
            gated=[f.parent.name for f in routes if json.loads(f.read_text())['route']=='wm']
            out.append('  主动请求 WM 的决策编号：'+(', '.join(gated) if gated else '无'))
        out.append('')
    out.append('入箱达标数按物体条件计数，可能跳项。样本量为每题两次；配对进度差不能单独证明某次预测造成改变。')
    return '\n'.join(out)+'\n'
