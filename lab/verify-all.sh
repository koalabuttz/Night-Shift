#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p proof
python3 joy/block/tests/storefront.py > proof/shops.txt
python3 lab.py > proof/lab.txt
python3 coherence.py >proof/coherence.txt
python3 memories.py >proof/memory.txt
python3 measure.py >proof/measure.txt
python3 columns.py
python3 compare.py >proof/compare.txt
python3 drivecheck.py >proof/fixed-drive.txt
python3 motion.py >proof/motion.txt
python3 verify_glide.py >proof/release.txt
node streets.js >proof/streets.txt
node footsteps.js >proof/footsteps.txt
python3 parity.py > proof/parity.txt
node fuzz.js > proof/fuzz.txt
python3 timing_irq.py >proof/timing.jsonl
python3 cadence.py >proof/cadence.txt
if test -n "${BROWSER:-}"; then
 python3 viewtest.py >proof/browser.txt
 python3 test_demo.py >proof/demo.txt
 python3 profiletest.py >proof/profiletest.txt
fi
if test "${VIDEO:-0}" = 1; then
 node video.js
 python3 video.py
 python3 splitview.py
fi
