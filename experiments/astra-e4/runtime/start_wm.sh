#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
here=$PWD
old=../astra-long-failures-bcd-20261111
mkdir -p logs validation
test -e initial_references || ln -s "$old/initial_references" initial_references
src=/nvme01/dingli/agent-wm/cosmos25-work
for spec in 1,2,3,0:19166 4,5:19176 6,7:19186; do
  devices=${spec%:*}
  port=${spec#*:}
  (
    source "$src/env_cosmos.sh"
    export CUDA_VISIBLE_DEVICES=$devices WM_PORT=$port WM_VALIDATION_PATH="$here/validation/wm-$port.json" OMP_NUM_THREADS=4
    cd "$src/source-code"
    exec "$src/source-code/.venv/bin/python" -u "$here/wm_server.py"
  ) </dev/null >"logs/wm-$port.log" 2>&1 &
  echo "$!" >"logs/wm-$port.pid"
done
wait
