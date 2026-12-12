#!/bin/sh
# Run from the extracted project root, with requirements-measured.txt installed.
set -eu
export OPENBLAS_NUM_THREADS=1
mkdir -p data proof
python3 make_trials.py flow_wide_loom flow_solo wide_loom >proof/build.txt
python3 drive.py joy pulse flow_wide_loom
python3 targeted.py
python3 fixed.py joy flow_solo flow_wide_loom >proof/fixed.txt
python3 verify.py >proof/verify.txt
python3 results.py
python3 host.py
node parity.js >proof/parity.txt
node fuzz.js >proof/fuzz.txt
cmp flow_wide_loom/output/game/night-shift-v5.d64 Night-Shift-Pulse25.d64
cmp flow_wide_loom/block/.build/extracted.prg Night-Shift-Pulse25.prg
echo "Replay, program, disk and renderer checks passed."
