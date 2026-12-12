# Night Shift · Visibility cache

**Build 05 · v5**  
Cache street visibility and test storefront projections.

Night Shift is a street driving experiment for the Commodore 64. The assembly,
asset generators and disk builder live in [src/](src/).

## Build and verify

Use Python 3.12 and Make. From the repository root, run

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make check
```

This builds `dist/night-shift.d64` and `dist/night-shift.prg` and compares their
SHA-256 hashes with [release.json](release.json). Use `make` for local changes.
On a C64, mount the disk in drive 8 and enter `LOAD"*",8,1` followed by `RUN`.

## Experiments

Use `make lab` in a full clone to assemble the [lab](lab/) and its native baselines
in a fresh directory under `dist/`. Run the experiment scripts from there.
Run `python reproduce.py` to compare cached visibility with forced misses.

[GNU General Public License v3](LICENSE)
