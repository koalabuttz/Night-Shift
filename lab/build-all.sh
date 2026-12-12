#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p proof
python3 play/block/build.py > proof/baseline.txt
python3 joy/block/build.py > proof/build.txt
cp joy/output/game/night-shift-v5.d64 Night-Shift-Facet.d64
cp joy/block/.build/extracted.prg Night-Shift-Facet.prg
python3 host.py
python3 explorer.py
sha256sum -c disks.sha256
