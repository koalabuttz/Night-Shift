# Build history

This branch adds **Tempo** after the 23 original builds. Run `python tools/history.py build tempo` here to reproduce the experiment. The table below covers the original series on `main`.

Each numbered row links to the source tree for a playable build. The commit order follows development. Commit timestamps record the import. When two configurations shipped together, the second row is the one that the next build used as its starting point.

From a full clone of `main`, use the ID in the second column to reproduce a build. The results go into `dist/history/<id>/` and the current checkout stays in place.

```sh
python tools/history.py list
python tools/history.py build v1
python tools/history.py build pulse25
python tools/history.py verify
```

The last command rebuilds the entire numbered sequence and verifies the disk and program hashes. It also checks each of the eight standalone web players. On an individual historical checkout use `make check` instead.

| # | Build ID | Change | Packed PRG bytes |
| ---: | --- | --- | ---: |
| 01 | [v1](https://github.com/koalabuttz/Night-Shift/tree/bba2cad7a0986c8868c2cc8457aa9d1407830a28) | Build the first driveable C64 street | 20,713 |
| 02 | [v2](https://github.com/koalabuttz/Night-Shift/tree/25d7905c75d1cad7a2b17d0ef186507f1ef3cb0d) | Add illuminated façades, roadside details and vehicle art | 23,932 |
| 03 | [v3](https://github.com/koalabuttz/Night-Shift/tree/2a8fa7e376ff2911aa9ade89b38d30071258681b) | Open up the skyline and draw sub-character curb edges | 25,719 |
| 04 | [v4](https://github.com/koalabuttz/Night-Shift/tree/816da127852d83f0240b4b5dd8d9497fefb29708) | Refine the façades and window patterns | 27,477 |
| 05 | [v5](https://github.com/koalabuttz/Night-Shift/tree/2a22b3e409f0d14cd4428fa06e24d6ea543d7dcc) | Cache street visibility and test storefront projections | 27,722 |
| 06 | [v5-ray-reuse](https://github.com/koalabuttz/Night-Shift/tree/382de8b32123e31272b2460cf0aeb81966048ba4) | Reuse adjacent ray hits where the wall projection agrees | 27,887 |
| 07 | [streetcompiler](https://github.com/koalabuttz/Night-Shift/tree/a4e022b23859454f5ca0b5d6137064bb9e4852bc) | Bake street geometry and camera lookups into the program | 31,160 |
| 08 | [afterglow](https://github.com/koalabuttz/Night-Shift/tree/f4807755b7f40ff9ab61b660fad545ed68e6d513) | Light the skyline and bring neon reflections to the street | 32,598 |
| 09 | [prism](https://github.com/koalabuttz/Night-Shift/tree/2097b97f3f2533620e28d04e4b8f1113e466d592) | Refine roof silhouettes, lane detail and dynamic lighting | 33,346 |
| 10 | [avenue](https://github.com/koalabuttz/Night-Shift/tree/dc92beca27bda7e3a8a6c4a5618cbe949f870032) | Separate the roadway, curbs and sidewalks | 33,196 |
| 11 | [north-quay](https://github.com/koalabuttz/Night-Shift/tree/a9b7c20036bcf0d87ed35d4a63a848696b15ebb0) | Clarify the bridge crest and its rails | 33,434 |
| 12 | [residents-32k](https://github.com/koalabuttz/Night-Shift/tree/cf841098e088585939956c1c50d131e007be9393) | Give 32,768 residents persistent identities | 35,526 |
| 13 | [residents-16k](https://github.com/koalabuttz/Night-Shift/tree/c124825814e8e61b7f5689a3bd7a72680013c317) | Trade population size for space in the playable city | 35,531 |
| 14 | [joyride](https://github.com/koalabuttz/Night-Shift/tree/57210d029e2471613ea4b307a86987b03f6e4cb7) | Add drivable traffic, on-foot exploration and police pursuit | 37,654 |
| 15 | [footwork](https://github.com/koalabuttz/Night-Shift/tree/5d4f4a20a64f936a0237a18e79fe1f2be8e7a59b) | Animate pedestrians and refine their silhouettes | 38,752 |
| 16 | [sweep](https://github.com/koalabuttz/Night-Shift/tree/9eda2ca7444b30d1b7dc6f7736717d3d7864eec3) | Specialize the street geometry renderer | 38,522 |
| 17 | [coast](https://github.com/koalabuttz/Night-Shift/tree/eebbe19f6b234982c1754644ac5801601cd8268e) | Compile coverage, roof and band drawing paths | 38,080 |
| 18 | [glide](https://github.com/koalabuttz/Night-Shift/tree/4b431f1b19357be0009184ce4d97fb4966746aa5) | Cache actor poses and shorten common rendering paths | 38,371 |
| 19 | [forge](https://github.com/koalabuttz/Night-Shift/tree/818ed9d8fd9f1a5e19ccbfb1e8986fddb8ec15d5) | Search for faster road drawing plans and freeze the speed winner | 38,701 |
| 20 | [forge-lean](https://github.com/koalabuttz/Night-Shift/tree/2f6964680b416701bd57985f7038547147dab264) | Select the compact road plan as a second build | 38,257 |
| 21 | [facet](https://github.com/koalabuttz/Night-Shift/tree/9a18d1f02d0ecf8e3103be352faaaaed6ca978ba) | Specialize visibility across traversable street approaches | 38,398 |
| 22 | [pulse](https://github.com/koalabuttz/Night-Shift/tree/a1ebd73729e1ad67904888b5aabf7a7dcd9c32ab) | Sample the live car heading just before selecting its sprite | 38,400 |
| 23 | [pulse25](https://github.com/koalabuttz/Night-Shift/tree/7a8992c367627c2cffb83cb88e5254d13f104926) | Update the player sprite between street redraws and share roof code | 38,813 |

## Experimental branches

The Pulse 25 archive contains three other native programs. Each branch has a standalone `make check`. Player descends from Pulse. The other two branches both start at Player.

| Branch | Isolated change | Packed PRG bytes |
| --- | --- | ---: |
| [research/player](https://github.com/koalabuttz/Night-Shift/tree/research/player) | Independent player sprite updates | 38,631 |
| [research/flow-solo](https://github.com/koalabuttz/Night-Shift/tree/research/flow-solo) | Player plus the steering lookup | 38,715 |
| [research/wide-loom](https://github.com/koalabuttz/Night-Shift/tree/research/wide-loom) | Player plus the wide sprite test and shared roof dictionary | 38,731 |

The released Pulse 25 combines all three passes. The Continuum and Loom probes in the Pulse lab analyze captured frames offline. The two Residents Reunion disks contain saved encounters and use the same programs as the standard Residents disks.

## Source provenance

- The first three revisions combine surviving source snapshots with matching shared files from v4. Their generated disk images match the originals byte for byte.
- The later revisions use the source in each release or research archive. The generators retain their original internal filenames. The build wrapper creates their expected directories in a temporary workspace and copies final products into `dist/`.
- Forge Lean uses the compact plan from the Facet baseline. Pulse 25 applies the archived `flow_wide_loom` selection directly in the native builder. Its lab restores the unspecialized player before generating comparison trials.
- Disk hashes come from the original D64 images. Program hashes identify the PRGs extracted from matching images. The standalone HTML hashes come from the distributed players. These checks establish artifact identity. They cannot establish that every comment or shared source file was identical in the original workspace.
