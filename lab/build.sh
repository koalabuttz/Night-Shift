#!/bin/sh
set -eu
cd "$(dirname "$0")"
for build in baseline candidate compiled
do
    mkdir -p "$build/block/.build" "$build/output/game"
    python3 "$build/block/build.py"
    python3 "$build/block/tests/storefront.py"
done
