"""Recover transport interruptions and release this batch's Cosmos workers at completion."""
import fcntl
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parent
lock = (root/"supervisor.lock").open("w")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
archive = root/"technical-attempts"

while True:
    status = json.loads((root/"batch-progress.json").read_text())
    if status["state"] == "completed" and status["completed"] == status["planned"]:
        for pidfile in (root/"logs").glob("wm-*.pid"):
            pid = int(pidfile.read_text())
            cmd = Path(f"/proc/{pid}/cmdline")
            if cmd.exists() and os.fsencode(root/"wm_server.py") in cmd.read_bytes().split(b"\0"):
                os.kill(pid,signal.SIGTERM)
        break
    if status["state"] == "technical_error":
        failed = [r for r in status["results"] if r.get("success") is None]
        if len(failed) != 1:
            break
        row = failed[0]
        reason = str(row.get("error","")).lower()
        if not any(k in reason for k in ("429","connection refused","connection reset","timed out","connection error","rate limit")):
            break
        attempts = archive/row["run_id"]
        attempts.mkdir(exist_ok=True, parents=True)
        if len(list(attempts.iterdir())) >= 2:
            break
        try:
            ready = json.load(urllib.request.urlopen("http://127.0.0.1:19864/",timeout=5))["status"] == "ready"
        except (ValueError, OSError):
            ready = False
        if ready:
            # Confirm the controller released the lock before moving a finished
            # technical attempt. Reuse valid results through run_batch's checks.
            with (root/"batch.lock").open("a") as controller:
                try:
                    fcntl.flock(controller,fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    time.sleep(5)
                    continue
                (root/"runs"/row["run_id"]).rename(attempts/str(time.time_ns()))
            with (root/"logs"/"batch-launch.log").open("ab") as log:
                subprocess.run([sys.executable,"-u","run_batch.py"],cwd=root,stdout=log,stderr=log)
    time.sleep(30)
