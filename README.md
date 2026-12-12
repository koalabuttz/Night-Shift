# Night Shift

Drive through a neon city on a 64 KB Commodore 64. Leave your car, take a taxi for a spin, wave to someone on the sidewalk, then come back twelve hours later and see who remembers you.

**Why build this?** At WYŁOM Research we use modern computers and AI to look for techniques that give older machines new abilities. We can spend days searching for a rule that a stock C64 can use in a handful of instructions. The game must still work when the search is over and every model is gone.

[Read the research proposal](docs/proposal.md) · Can we show you the street around a corner sooner and keep every window in the right place?

![A pink car on the avenue at sunset](docs/sunset.png) ![A taxi turning between two pedestrians](docs/taxi.png)

These frames come from the **Pulse 25** CPU replay. The car can turn between street redraws, so the first movement of the steering wheel can show up before the next view of the city is ready.

[Browse all 23 builds](docs/history.md) · [Explore the experiments](docs/research.md) · [Read the license](LICENSE)

## Build and play

Use Python 3.12, Make and a full Git clone. Only the host build tools need Python.

```sh
git clone https://github.com/koalabuttz/Night-Shift.git
cd Night-Shift
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make web
```

| File | How to use it |
| --- | --- |
| `dist/night-shift.html` | Open locally in a browser. Select **Taxi demo** and take over with any driving control. |
| `dist/night-shift.d64` | Mount a writable copy in drive 8. Enter `LOAD"*",8,1`, then `RUN`. Use joystick port 2 and start with the stick neutral. |
| `dist/night-shift.prg` | Load the standalone program. Saving still requires a disk. |

`make web` checks all three outputs against [the release hashes](release.json).
Use `make check` for just the disk and program, or `make` while changing the native code.
Keep saved games on a separate copy of the disk. Rebuilding replaces the files in `dist/`.

## Controls

| Action | Commodore 64 | Browser |
| --- | --- | --- |
| Accelerate or walk / brake or reverse | Up / down | W / S or arrow keys |
| Steer | Left / right | A / D or arrow keys |
| Enter or leave a car at low speed | Fire | Space or E |
| Handbrake turn at speed | Fire and steer | Space or E and steer |
| Wave | Space | X |
| Ledger / advance 12 hours | F1 / F3 | 1 / 3 |
| Save / load | F5 / F7 | 5 / 7 |

## Work on the game

- [src/engine.asm](src/engine.asm) contains the native engine. [src/build.py](src/build.py) compiles the city, generates assembly, packs the program and writes the disk.
- [web/](web/) runs the packed program in a browser CPU simulator. The map, input panel and simulated audio belong to the browser.
- [lab/](lab/) contains the current replay and comparison experiments. [Earlier labs](docs/history.md) live with the builds they measured.
- [tools/](tools/) provides isolated builds and history lookup. Try `python tools/history.py build joyride` to recreate the first Joyride build without changing your checkout.

The replay checks exercise simulated CPUs. Real VIC-II timing, joystick latency and drive behavior still need hardware testing.
