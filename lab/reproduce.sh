#!/bin/sh
# Run in the directory prepared by tools/lab.py.
set -eu
export OPENBLAS_NUM_THREADS=1
mkdir -p proof data
python3 drive.py joy flow_wide_loom tempo
python3 targeted.py
python3 fixed.py flow_wide_loom tempo >proof/fixed.txt
python3 verify.py >proof/verify.txt
python3 clocks.py >proof/clocks.txt
python3 results.py
python3 host.py
node parity.js >proof/parity.txt
node fuzz.js >proof/fuzz.txt
echo "Temporal, visual, input and browser checks passed."
