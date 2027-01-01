#!/usr/bin/env bash
# wait for step 2a, then run steps 3 and 4; each step logs to logs/stepXX_run.out
set -u
cd "$(dirname "$0")"; R=$(cd ../.. && pwd)
PY=$R/.venv/bin/python; L=$R/logs
until grep -q "^EXIT" $L/step02a_run.out; do sleep 20; done
grep -q "^EXIT 0" $L/step02a_run.out || { echo "step02a failed" > $L/step03_run.out; echo "EXIT 1" >> $L/step03_run.out; exit 1; }
$PY step_03_positions.py A B > $L/step03_run.out 2>&1; rc=$?; echo "EXIT $rc" >> $L/step03_run.out; [ $rc -eq 0 ] || exit $rc
$PY step_04_calibration.py > $L/step04_run.out 2>&1; echo "EXIT $?" >> $L/step04_run.out
