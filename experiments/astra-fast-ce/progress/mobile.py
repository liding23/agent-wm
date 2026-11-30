"""Publish the compact mobile progress view in one private GitHub issue."""
import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import time

REPO = "liding23/agent-wm"
TITLE = "Astra6 实验进度（自动更新）"
BEGIN = "<!-- astra-live-progress:start -->"
END = "<!-- astra-live-progress:end -->"
ROOT = Path.home() / "Library/Application Support/AgentWM/fast-ce-progress"
GH = Path.home() / ".local/bin/gh"
TASKS = {"scene54_revisit_10": "勺子往返", "comp_ordered_bin_10": "十件按序入箱"}
MODELS = {"cosmos3-nano": "Cosmos3-Nano", "ctrl-world": "Ctrl-World",
          "jepa-wms-droid": "JEPA-WMs · DROID", "pointworld-small-droid": "PointWorld · small-droid"}
STATUS = {"queued":"待跑","active":"运行中","passed":"成功","failed":"失败",
          "technical":"技术中断","missing":"缺记录","awaiting_adapter_validation":"待适配验证",
          "running":"运行中","completed":"已结束","success":"成功"}
BATCH = {"running":"运行中","completed":"已结束","technical_error":"技术中断","stopped":"已停止"}


def api(endpoint, body=None, method=None):
    cmd = [str(GH), "api", endpoint]
    if body is not None:
        cmd += ["--method", method, "--input", "-"]
    res = subprocess.run(cmd, input=json.dumps(body) if body is not None else None,
                         text=True, capture_output=True, timeout=35)
    if res.returncode:
        raise RuntimeError(res.stderr.strip()[:300])
    return json.loads(res.stdout)


def finished(rows):
    return sum(r["state"] in ("passed","failed") for r in rows)


def render(snapshot):
    stamp = datetime.fromtimestamp(snapshot["at"], timezone(timedelta(hours=8))).strftime("%m-%d %H:%M:%S")
    all_runs = snapshot["items"]
    new = [r for r in all_runs if not r["reused"]]
    priority = [r for r in new if r["task"] in TASKS]
    alt = snapshot["alternatives"]
    age = time.time()-snapshot["at"]
    state = BATCH.get(snapshot["batch"],snapshot["batch"])
    if snapshot["batch"] == "running" and not snapshot["controller_alive"]:
        state = "控制进程未运行"
    lines = [BEGIN, f"**最后采集　{stamp}（北京时间）**", "",
             "约每 2 分钟同步。手机下拉刷新可查看新数据。若采集时间已超过 5 分钟，请以该时间为准。",""]
    if age > 180:
        lines += ["**同步延迟，以下保留上一次成功采集的记录。**",""]
    lines += [f"**C / E + Cosmos 2.5 批次{state}。** C / E 补跑已结束 **{finished(new)}/{len(new)}** 局，其中优先两题 **{finished(priority)}/{len(priority)}** 局。另有 {sum(r['reused'] for r in all_runs)} 局历史记录。",""]
    active = [r for r in all_runs + alt if r["state"]=="active"]
    for r in active:
        lines += [f"**当前局　{TASKS.get(r['task'],r['task'])} · {r['group']} 第 {r['repeat']} 局**","",
                  f"- 已完成 {r['decisions']} 轮决策，执行 {r['steps']} / {r['budget'].get('control_steps','—')} 个控制步。",
                  f"- 已有预测结果的 WM 调用轮数为 {r['wm_rounds']}。"]
        a = r.get("achieved")
        if isinstance(a,list):
            what = "环境已记分" if r["task"]=="scene54_revisit_10" else "轨迹子项（正式入箱还需核对接触和顺序）" if r["task"]=="comp_ordered_bin_10" else "轨迹子项"
            lines.append(f"- {what} {sum(a)}/{len(a)}。")
        lines.append("")
    lines += ["### 两道优先题","", "| 任务与组别 | 第 1 局 | 第 2 局 | 第 3 局 | 第 4 局 |","|---|---|---|---|---|"]
    for task,label in TASKS.items():
        for group in ("C","E"):
            subset = {r["repeat"]:r for r in all_runs if r["task"]==task and r["group"]==group}
            cells = [STATUS.get(subset[n]["state"],"未知") if n in subset else "—" for n in range(1,5)]
            lines.append("| "+" | ".join([f"{label} · {group}",*cells])+" |")
    lines += ["","E 使用 Cosmos 2.5。已结束包括原生成功和有效策略失败。","",
              "### 替代世界模型","","| 世界模型 | 已结束 | 当前阶段 |","|---|---|---|"]
    for key,label in MODELS.items():
        rows = [r for r in alt if r["wm"]==key]
        phases = "、".join(STATUS.get(k,k) for k in dict.fromkeys(r["state"] for r in rows))
        if key=="cosmos3-nano" and snapshot["cosmos3_inputs"]:
            phases += f" · 已校验 {snapshot['cosmos3_inputs']} 条候选动作"
        lines.append(f"| {label} | {finished(rows)}/{len(rows)} | {phases} |")
    lines += ["","### 九题覆盖","","| 任务 | C 已结束（成功） | E 已结束（成功） |","|---|---|---|"]
    for task in dict.fromkeys(r["task"] for r in all_runs):
        cells = []
        for g in ["C","E"]:
            rows=[r for r in all_runs if r["task"]==task and r["group"]==g]
            cells.append(f"{finished(rows)}/{len(rows)}（{sum(r['state']=='passed' for r in rows)}）")
        lines.append("| "+" | ".join([TASKS.get(task,task),*cells])+" |")
    lines += ["",END]
    return "\n".join(lines)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--initialize",action="store_true")
    args=parser.parse_args()
    base="repos/"+REPO
    if api(base)["private"] is not True:
        raise RuntimeError("Mobile updates require the private experiment repository.")
    view=render(json.loads((ROOT/"live-progress.json").read_text()))
    target=ROOT/"mobile-issue.json"
    if target.exists():
        number=json.loads(target.read_text())["number"]
        old=api(f"{base}/issues/{number}")
        body=old["body"] or ""
        if old["state"]!="open" or body.count(BEGIN)!=1 or body.count(END)!=1:
            raise RuntimeError("The managed progress section is unavailable.")
        new=body.split(BEGIN)[0]+view+body.split(END)[1]
        if body!=new:
            api(f"{base}/issues/{number}",{"body":new},"PATCH")
        return
    if not args.initialize:
        raise RuntimeError("Initialize the mobile dashboard before scheduling updates.")
    existing=api(base+"/issues?state=open&per_page=100")
    issue=next((i for i in existing if i["title"]==TITLE and BEGIN in (i["body"] or "")),None)
    if issue is None:
        issue=api(base+"/issues",{"title":TITLE,"body":view},"POST")
    target.write_text(json.dumps({"number":issue["number"],"url":issue["html_url"]}))
    print(issue["html_url"])


if __name__=="__main__":
    main()
