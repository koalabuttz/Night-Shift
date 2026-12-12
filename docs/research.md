# Reproduce a drive

This guide reproduces Pulse 25 on `main`. The [research proposal](proposal.md) explains why we're building Night Shift, what the Tempo experiment taught us and what to try next.

Pulse 25 lets the player sprite change on a 25 Hz simulation tick while the street redraws at its own pace. The test follows the same taxi through four handbrake turns. It measures the time from the first steering sample to publication of an angled sprite. It ends before display scanout.

## Current lab

Start in a full clone of `main` with [the build environment](../README.md) active. Install Node.js for the JavaScript checks. This run used Node 24.

```sh
make check
python tools/lab.py --out dist/pulse-test
cd dist/pulse-test
sh reproduce.sh
```

Choose a fresh output directory for each run. Alternatively, `make lab` creates a new directory and prints its path. The script retrieves the Facet and Pulse source trees from local Git history and rebuilds them alongside the unmodified player trial. The [trial generator](../lab/make_trials.py) then produces the three combinations used in the comparison.

| Inspect | What to look for |
| --- | --- |
| `proof/results.json` | Steering delay, full street redraws and matched rendering cost |
| `proof/verify.txt` | 600 sprite ownership cases and 400 views across four routes |
| `proof/parity.txt` | Browser and Python CPU state over 424 steps at each interrupt budget |
| `proof/fuzz.txt` | Additional simulated input sequences |
| `data/` | Per-tick, per-frame and per-event records for individual routes |

At 19,700 simulated cycles per interrupt, the four turn delays averaged 42.65 ms. The street redrew 93 times in the 12.56-second measurement window. Reflections and other actors wait for a street redraw, so a reflection can lag the car. The four measured turns are all left turns in one city. The second budget, 17,200 cycles, is a sensitivity check. Neither budget models a complete VIC-II raster.

The two README frames are RGB samples 8 and 51, indexed from zero, in `data/flow_wide_loom-19700-tour.npz`. The original experiment notes are retained as [archive text](../lab/archive-notes.txt). References there to packaged binaries and recorded media refer to the original distribution.

## Earlier experiments

Use a separate Git worktree to run an older lab without disturbing the current checkout. For example, the Forge build holds the search code, candidate plans, winners and selection rules.

```sh
git worktree add --detach ../night-shift-forge "$(git log -1 --format=%H --grep='^Night-Shift-Build: forge$')"
cd ../night-shift-forge
python tools/lab.py --out dist/search
cd dist/search
python run_search.py --help
```

Each lab restores its historical folder names and comparison builds. Check the lab's `requirements-measured.txt` and original notes before running optional scripts. Some need SciPy, a C compiler, FFmpeg or a browser. Comparison videos, saved captures and compiled outputs are excluded from the repository.

To regenerate the two Reunion demo disks, use the `residents-16k` revision and run `python reunion.py` followed by `python demo.py` inside its prepared lab. Both disks add a saved encounter to the corresponding Residents program.
