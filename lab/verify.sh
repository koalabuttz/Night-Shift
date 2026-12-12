#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p results frames
python3 population.py >results/coverage.txt
python3 fine/block/tests/storefront.py >results/storefront.txt
python3 play/block/tests/storefront.py >results/storefront-play.txt
python3 -u inspect_book.py >results/ledger.txt
python3 verify_people.py 9358 0 >results/lookupA.txt
python3 verify_people.py 3a7c 1 >results/lookupB.txt
python3 -u persistence.py >results/storage.txt
python3 -u reunion.py >results/reunion.txt
python3 -u replay.py >results/replay.txt
python3 -u capacity.py >results/capacity.txt
python3 census.py >results/census.txt
python3 demo.py
python3 export.py
cp results/drive.gif Night-Shift-Residents.gif
python3 atlas_test.py >results/atlas.txt
python3 interrupted.py >results/interrupts.txt
sha256sum -c release.sha256
