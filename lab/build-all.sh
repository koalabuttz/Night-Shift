#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p proof
python3 play/block/build.py > proof/baseline.txt
python3 joy/block/build.py > proof/build.txt
cp joy/output/game/night-shift-v5.d64 Night-Shift-Forge.d64
cp joy/block/.build/extracted.prg Night-Shift-Forge.prg
python3 host.py
python3 lean_build.py > proof/lean-build.txt
sha256sum -c disks.sha256
