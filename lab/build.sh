#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p results frames
for name in north fine play
do
  python3 "$name/block/build.py" > "results/$name-build.txt"
done
sha256sum -c disks.sha256
