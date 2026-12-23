# Hand-off for the sw-apl repository owner

console-3D does not edit sw-apl. This note says what changed in the models
sw-apl uses after the 2026-12-22 spot-the-differences feedback, so the sw-apl
owner can copy the new GLBs in and adjust their code. The sha256 values are
refreshed at the end of the saga; `docs/live/models.json` and
`spot/web/data/manifest.json` list the published ones.

## Behaviour changes to handle

1. **Every screen is blank.** Models no longer carry screen artwork (the 3279
   area chart, the MacBook APL wallpaper, the dual PC's green text and graphics
   are gone; the `textures/3279-area-chart.png` and `macbook-apl-screen.png`
   files were deleted). Each screen is dark, non-emissive glass with its UVs
   kept, so sw-apl can put its own canvas or texture on it at run time. Mesh
   names to target:

   | Model | Screen node |
   |---|---|
   | 3279 | `static 3279 graphics screen` (material `3279 graphics screen`) |
   | MacBook | `MacBook open display` (material `MacBook APL wallpaper`, name kept) |
   | Dual PC | `static left APL monitor green phosphor`, `static right graphics monitor green phosphor` |
   | TRS-80 | `static unpowered gray CRT phosphor` |
   | 5100 | `5100 display screen assembly` |

2. **The 2741's paper is hidden by default.** The node `2741 loaded paper
   sheet` is still in the GLB, with glTF `extras: {"hidden": true}`. Three.js's
   GLTFLoader puts that in `object.userData.hidden`; to keep it hidden, set
   `object.visible = false` for such nodes after loading, and show it when
   sw-apl prints to the 2741. console-3D's viewers do exactly this.

3. **Shapes changed** (names of interactive parts were kept wherever the
   part survived): the 2741 is wider (0.640 m) with a new front face; the 1053
   has labelled TAB/SPACE/RETURN keys (now left to right in that order) and a
   new tab set/clear button; the 3279 front is 0.528 x 0.370 m with a new
   stand and keyboard case; the TRS-80 is the later Model I with the numeric
   keypad, stock key layout and two Mini Disk drives. Re-check any camera
   positions or hit areas sw-apl hard-codes for these.

## Files to copy

The accepted GLBs are in `work/<model>/out/` (not committed) and published
under `docs/live/<model>/` and `docs/spot/data/<model>/`. The 1130 and 5100
are built from the vendored copies in `external/` (see their `VENDORED.md`);
their upstream owners have their own hand-offs beside this file.
