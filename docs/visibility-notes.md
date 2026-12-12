# When two matching ends hide a different middle

[Back to the proposal](proposal.md) · Parallax pilot measurements

Can the C64 trace just the two ends of a strip of wall and infer what lies between? Here is one place to start testing. Put the camera at `(104, 9)`, set the heading byte to `20` and inspect the last four columns of [Tempo](https://github.com/koalabuttz/Night-Shift/tree/61e752e6e9dbfc25b0c6449b9b51a782a2575957).

| Screen column, counting from zero | 36 | 37 | 38 | 39 |
| --- | ---: | ---: | ---: | ---: |
| Wall gap | 16 | 16 | 16 | 16 |
| Material | 2 | 2 | 2 | 2 |
| Depth | 13 | 13 | 13 | 13 |
| Façade section (`wallbay`) | 8 | 8 | **16** | 8 |

Copying the outer section across the strip gives column 38 the wrong window information. A depth test would pass.

## Can we compile the exceptions?

For each view, divide the screen into ten nonoverlapping groups of four. A hit records the wall axis, direction of travel along that axis, wall gap, material and section. Try sharing one decision bit across every camera position and every fourth heading in the list of 64 headings. One failure anywhere blocks the whole class.

```python
blocked = 0
for origin, angle in domain:
    hits = trace40(origin, angle)
    for group in range(10):
        a, b, c, d = hits[4 * group : 4 * group + 4]
        bit = 10 * ((angle >> 2) & 3) + group
        if a == d and (b != a or c != a):
            blocked |= 1 << bit
```

The sweep covered **505,856 views**. Use integer coordinates from 0 to 127 on both axes. Keep open cells where `city[16 * (y >> 3) + (x >> 3)] == 0`, excluding `x >= 116 and 40 <= y < 64`. That leaves 7,904 origins. At each, test heading bytes 0 through 252 in steps of four. Run Tempo's column selection in screen order and sample at `windowcolumn`. The probe skipped drawing. Its hit records agreed with the full renderer on the 92 taxi views and 400 other lab poses.

| Filter | Groups | Groups with a conflicting interior hit |
| --- | ---: | ---: |
| All groups | 5,058,560 | — |
| Matching endpoints | 2,952,286 | 976 |
| Matching endpoints and a clear bit | 2,336,900 | 0 |

The resulting five bytes are `00 00 A9 50 22`, least significant byte first. The example above sets bit 19. Regenerate this mask whenever the map or tracing rules change. Trace normally outside the tested domain.

This checks section identity within the sweep. A native shortcut would still have to calculate perspective and depth, preserve the state needed by later columns and match the decoded image. On the taxi replay, 264 groups qualified. That puts an upper bound of 528 candidate interior columns out of 3,680. Tempo already reuses some rays. The net cycle saving could be negative.

## Why remember façades?

Follow the [Tempo replay procedure](https://github.com/koalabuttz/Night-Shift/blob/61e752e6e9dbfc25b0c6449b9b51a782a2575957/docs/research.md#reproduce) with seed `$9358` at 19,700 cycles per interrupt. Replay each camera at its recorded `stamp`. Keep full views completed on ticks 31 through 344 inclusive. The 92 views contain 697 runs of adjacent columns sharing a wall plane, facing and material.

Across views, replace wall gap with the world coordinate of the plane, computed as camera coordinate plus signed gap. Count a match anywhere in the preceding full view, even at a different screen position. Compare section identity and drawing parameters independently.

| Heading across successive views | Columns | Section seen before | Drawing parameters seen before |
| --- | ---: | ---: | ---: |
| Unchanged | 2,840 | 2,749 (96.8%) | 1,019 (35.9%) |
| Changed | 800 | 695 (86.9%) | 64 (8.0%) |

At `drawcolumn`, compare `top bot roofcut basecut slope bandkey curbrow curbcut curbindex grade` as one tuple. These counts measure recurrence. A cache also has to find and update each entry cheaply enough to pay for itself.

These are exploratory measurements. The replay supplies the inputs. The first Parallax deliverable is an independent implementation of both probes with the four-column failure above as a regression test.
