#!/bin/sh
set -eu
cd "$(dirname "$0")"
for build in baseline compiled glow
do
    mkdir -p "$build/block/.build" "$build/output/game"
    python3 "$build/block/build.py"
    python3 "$build/block/tests/storefront.py"
done
sha256sum -c disks.sha256
