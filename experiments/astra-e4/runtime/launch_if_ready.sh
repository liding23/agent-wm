#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
here=$PWD
source ../env_pilot.sh
export PYTHONPATH="$here:$PYTHONPATH"
for port in 19166 19176 19186; do
 until curl -fsS --max-time 3 "http://127.0.0.1:$port/" >/dev/null 2>&1; do
  kill -0 "$(cat logs/wm-$port.pid)" || exit 2
  sleep 5
 done
done
curl -fsS --max-time 5 http://127.0.0.1:19164/
python check_predictions.py
python smoke_routes.py
exec python -u run_batch.py
