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
python3 verify_forge.py >proof/release.txt
node streets.js >proof/streets.txt
node footsteps.js >proof/footsteps.txt
python3 parity.py > proof/parity.txt
node fuzz.js > proof/fuzz.txt
python3 timing_irq.py >proof/timing.jsonl
python3 cadence.py >proof/cadence.txt
python3 validate.py >proof/validate.txt
python3 lean_build.py --verify >proof/lean-build.txt
python3 controls.py >proof/controls.txt
python3 skyline.py >proof/skyline.txt
python3 brief.py runs/first >proof/feedback.json
python3 explorer.py
if test -n "${BROWSER:-}"; then
 python3 check_explorer.py >proof/explorer.txt
 python3 viewtest.py >proof/browser.txt
 python3 test_demo.py >proof/demo.txt
 python3 profiletest.py >proof/profiletest.txt
fi
if test "${VIDEO:-0}" = 1; then
 node video.js
 python3 video.py
 python3 splitview.py
fi
