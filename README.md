# Night Shift · Player

This is an experimental configuration from the Pulse 25 lab. Its purpose is to
isolate independent player sprite updates before the optional code generation passes. The released [Pulse 25 build](https://github.com/koalabuttz/Night-Shift/tree/main)
combines the steering lookup, unrolled sprite test and shared roof dictionary.

## Reproduce the trial

With Python 3.12 and Make, run

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make check
```

The native disk and program in `dist/` must match the SHA-256 digests in
[release.json](release.json). Mount a writable copy of the disk in drive 8,
enter `LOAD"*",8,1`, then `RUN`. Use joystick port 2.

[GNU General Public License v3](LICENSE)
