# Night Shift · Full viewport

**Build 03 · v3**  
Open up the skyline and draw sub-character curb edges.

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

[GNU General Public License v3](LICENSE)
