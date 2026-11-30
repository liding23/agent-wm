"""Wait for the loopback SSH forward before retrying the same policy request."""
import json
import time
import urllib.request
from openai import APIConnectionError


def bridge_ready():
    try:
        with urllib.request.urlopen("http://127.0.0.1:19864/", timeout=4) as response:
            return json.load(response).get("status") == "ready"
    except (OSError, ValueError):
        return False


def request_with_bridge_recovery(call, record, **kwargs):
    while True:
        try:
            return call(**kwargs)
        except APIConnectionError:
            if bridge_ready():
                raise
            start = time.time()
            record({"event": "bridge_unavailable", "unix": start})
            while not bridge_ready():
                time.sleep(10)
            record({"event": "bridge_recovered", "unix": time.time(), "wait_seconds": time.time()-start})
