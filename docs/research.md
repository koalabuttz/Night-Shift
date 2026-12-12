# Tempo · what needs a new street view?

A pedestrian can take a step before the road behind them changes. Tempo separates a few small visual changes from the cost of drawing all 40 columns. All decisions run in the native C64 program. The browser presents the resulting bytes.

## Try the comparison

Start the taxi demo with the **CPU 19,700** setting. Watch the crossing, the rev bar during acceleration and the taxi's first hard turn. Tap **Live layers** to hold the effects at the last completed view. Tap **Hold layers** to restore independent updates. Both settings run the same code. The **Fast** setting draws a full view on each step and bypasses this comparison.

| Layer | Update rule | Limits |
| --- | --- | --- |
| Player car | Check pose every 40 ms | The same car must still own four unclipped sprites. |
| Rev bar | Check speed every 40 ms | Only seven cells of a published driving view. Writes pause during the color transfer. |
| Walker poses | Advance the pose every fourth tick | A two- or four-frame bank keeps its direction. Greeting pauses suspend independent resident steps. |
| Patrol lights | Sample pursuit and phase every fourth tick | Only the published police pair may change color. A full red/blue cycle takes 320 ms. |
| Street and actor positions | Complete the native redraw or reuse an unchanged street | Occlusion, reflections and position still move in discrete steps. Feet can move before their owner advances. |

[The compiler pass](../src/tempo.py) records who owns each sprite after depth sorting. The interrupt reads a separate published copy. [The clock routine](../src/tempo.asm) changes pose bits inside the current bank and writes both sprite pointer tables. Disk and ledger operations disarm it. A scene publication catches up with any steps taken during drawing. The camera cache can ignore speed and the low two heading bits because the remaining street consumers quantize at those boundaries. Actors still use their full inputs.

## What changed

These are CPU simulation results from seed `$9358` and the [same recorded controls](../web/tour.json). The moving window spans 314 steps, or 12.56 s. The [raw summary](tempo-results.json) calls Pulse 25 by its compiler setting `flow_wide_loom`.

| Measurement | Pulse 25 | Tempo |
| --- | ---: | ---: |
| Packed PRG bytes | 38,813 | 35,730 |
| Mean foreground cycles for matched moving views | 123,930 | 122,494 |
| Full redraws at 19,700 cycles per interrupt | 93 | 92 |
| Additional cached presentations at that budget | 0 | 8 |
| Full redraws at 17,200 cycles per interrupt | 80 | 79 |
| Mean response on four left turns at 19,700 | 42.65 ms | 43.14 ms |
| Largest physics interrupt on the higher-budget tour | 4,625 cycles | 4,660 cycles |

Tempo did less work on average in the fixed-pose replay. During the live drive the new interrupts also consumed time and changed when the renderer sampled a pose. Both live budgets completed one fewer geometry redraw. The 100 presentations at the higher budget include eight that reused geometry.

Across the **entire 424-step tape** at the higher budget, the program made 52 independent car changes, 204 individual walking sprite changes, 25 police color changes and 27 rev bar changes. Multiple sprites can change on the same tick. These counts measure writes that changed visible state between presentations. They are not additional frames. Vehicle positions, speed, steering, pursuit and other recorded gameplay fields agreed across the shared tapes.

The [packer](../src/pack.py) now prices short, nearby matches separately. A two-byte token can copy 3–10 bytes at distances 1–2,047. Longer or more distant copies retain the three-byte encoding. The loader-only experiment reduced the original PRG to 35,429 bytes and added about 2.6% to simulated boot cycles. With Tempo installed the final PRG saves 3,083 bytes against Pulse 25. This frees load space. Runtime memory is still tightly packed. The height-zero projection shares a zero table with rotation, the headlight compiler trims transparent margins and the bridge clip buffer stays clear away from the bridge.

## Reproduce

From a full clone of this branch, activate [the build environment](../README.md) and install Node.js. The recorded run used Node 24.

```sh
make web
python tools/lab.py --out dist/tempo-test
cd dist/tempo-test
sh reproduce.sh
```

Choose a new output directory for each test. The lab rebuilds Facet for the shared camera tape, Pulse 25 for the comparison and Tempo for the candidate. The test compares decoded pixels and depth hashes for 189 matched views. A separate set of 400 poses compares complete decoded frames, all 40 wall depths and the first 48 VIC registers. There are also 600 steering ownership cases, 498 clock cases, a shutdown check and a byte comparison of the unpacked runtime image. Browser parity checks simulation state and cycle counts on both budgets and compares independent update totals. Node also exercises 12,000 more simulation steps.

Run `python compare.py` in the prepared lab with FFmpeg and DejaVu fonts for a silent, quarter-speed comparison. Optional browser checks use Playwright with the Chromium executable selected by `BROWSER`. Create `review/` before running `python viewtest.py` and `python demo_test.py`.

The four timed turns share a route and direction. The CPU hosts omit VIC-II contention, display scanout and physical controller latency. The browser holds a completed street to hide intermediate writes, so real hardware could reveal tearing. Hardware timing and drive behavior remain unverified.
