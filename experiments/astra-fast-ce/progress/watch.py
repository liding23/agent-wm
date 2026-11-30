"""Refresh the local HTML atomically, retaining the last successful SSH snapshot."""
import argparse
import fcntl
import json
import os
import subprocess
import shlex
import time
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(os.getenv("AGENT_WM_PROGRESS_DIR") or HERE.parents[2] / "outputs/astra-fast-20261128")
HOST = os.getenv("AGENT_WM_SSH_HOST", "a800-tr1")
PROJECT_ROOT = Path(os.getenv("AGENT_WM_REMOTE_ROOT", "/share/liujun/dingli/agent-wm"))
COHORT = PROJECT_ROOT / "ladder-work/pilot-step5/astra-fast-ce-20261128"
REMOTE = f"cd {shlex.quote(str(COHORT))} && python3 -"


def save(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(data)
    os.replace(tmp, path)


def update():
    cache = OUT / "live-progress.json"
    snapshot = json.loads(cache.read_text()) if cache.exists() else None
    try:
        reply = subprocess.run(["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=6",
                                "-o", "ServerAliveInterval=5", "-o", "ServerAliveCountMax=2",
                                HOST, REMOTE], input=(HERE/"snapshot.py").read_text(),
                               capture_output=True, text=True, check=True, timeout=22)
        snapshot = json.loads(reply.stdout)
        if not isinstance(snapshot["items"], list) or not snapshot["items"]:
            raise ValueError("empty queue")
        save(cache, json.dumps(snapshot, ensure_ascii=False))
        ok = True
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        ok = False
        print(time.strftime("%F %T"), type(error).__name__, str(getattr(error, "stderr", "") or "")[-240:], flush=True)
    data = json.dumps(dict(ok=ok, snapshot=snapshot), ensure_ascii=False).replace("<", "\\u003c")
    html = (HERE/"page.html").read_text().replace("/*SNAPSHOT*/null", data)
    save(OUT/"实验进度.html", html)
    return ok



class PageHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/", "/index.html"):
            self.send_error(404)
            return
        page = OUT/"实验进度.html"
        if not page.exists():
            self.send_error(503)
            return
        body = page.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lock = (OUT/"live-progress.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if not args.once:
        server = ThreadingHTTPServer(("127.0.0.1", 19868), PageHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
    while True:
        ok = update()
        if args.once:
            raise SystemExit(0 if ok else 1)
        time.sleep(30)
