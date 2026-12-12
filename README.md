# Night Shift · Pulse 25

**Build 23 · pulse25**  
Update the player sprite between street redraws and share roof code.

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

Run `make web` to build and verify the offline player in `dist/night-shift.html`.

## Experiments

Use `make lab` in a full clone to assemble the [lab](lab/) and its native baselines
in a fresh directory under `dist/`. Run the experiment scripts from there.
The original lab notes describe the archive layout. Generated reports, captures
and media referenced there are omitted from Git.

[GNU General Public License v3](LICENSE)
