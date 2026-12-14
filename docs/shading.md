# Baked ambient occlusion and browser shading

Feedback on the browser 2741: the flat, base-color-only view makes the
machine's geometry hard to make out, and subtle baked ambient occlusion (AO)
would help without making the model harder to run. This records how the 2741
GLB now carries baked AO, how to review it, and what a viewer needs to show it.

Live preview: <https://softwarewrighter.github.io/console-3D/live/>
(local: `just shading-serve`, then <http://localhost:5804/>).

## Why the browser view looked flat

The GLB has always carried physically based materials (base color, roughness,
metalness). The Selectric animation viewer (`web/animate.js`) and viewers copied
from it replace every material with `MeshBasicMaterial` for speed. That shows
base color only, so lights, shading and shadows have no effect. The static
model-viewer pages light the model and were not affected.

## The bake

`bake_ao()` in `scripts/console_scene.py` runs in `finish()` after static
batching and before the glTF export. It runs for every model listed in
`BAKE_AO`, by default all nine: 1053, 2741, 5471, trs80, pcdual, 3279, 029,
cor24 and macbook.

- Every exported mesh gets a second UV set, `ambient occlusion`, made by Smart
  UV Project into one shared square atlas. Blender's `pack_islands` then
  repacks it, but on most of these scenes it collapses the islands or pushes
  them outside the image (the first 2741 bake used only 7% of its atlas; the
  first TRS-80, dual-PC and COR24 bakes came out black). The build measures
  the layout and falls back to Smart Project's own spacing when the packed one
  is out of bounds or covers under 30%, and fails rather than bake an
  unusable atlas. `report.json` records the method and the coverage (53–82%).
  Meshes without UVs first get an empty `UVMap`, so the AO set is always
  `TEXCOORD_1`.
- Reach and size follow the model: the AO distance is 10.5% of its largest
  dimension (1 cm for the COR24 board, 14 cm for the 029 keypunch), and models
  over 1.2 m (the 029) get a 2048 px atlas.
- Cycles bakes AO (default 1024 px, 512 samples) with a
  temporary ground plane that is not exported, so the base darkens where it
  meets the desk.
- Clear parts (the 1053's acrylic hood, the 5471's paper deflector) get no
  occlusion and shade nothing beneath them: wholly clear meshes are hidden
  during the bake, and a mesh that mixes clear and opaque faces bakes from a
  copy without its clear faces.
- Static parts are baked with the moving carrier and type element hidden, so
  no occlusion is left where the carrier travels. The carrier is then baked
  with everything present.
- The atlas is saved as JPEG (`<stem>-ao.jpg`, 100–600 KB) and wired into
  each material through a `glTF Material Output` group's Occlusion input. The
  exporter writes it as `occlusionTexture` with `texCoord: 1`. Cycles renders ignore it, so the review renders are unchanged.
- Small printed overlays (key legends, badges, plates, scales: textured
  materials under 2% of the model's surface) get no occlusion. Their atlas
  islands are only a few texels wide, so their own AO turned the print near
  black; the first accepted 2741 bake had this. The surfaces under them carry
  the occlusion. Large printed surfaces keep it: the COR24's board artwork,
  the 3279's screen, the MacBook display.
- `report.json` gains an `ambient_occlusion` entry that lists the overlays and
  clear parts left out. The build asserts that every other GLB material has an
  occlusion texture.

Overrides: `AO_SIZE`, `AO_SAMPLES`, `AO_DISTANCE`, `AO_QUALITY` (JPEG),
`AO_DECAL_SHARE` (default .02), and `BAKE_AO` (a comma list; empty bakes none).

## Acceptance, 2026-12-14

Geometry is unchanged in all nine (same meshes, triangles and bounds); each was
reviewed in all four shadings in the preview. The 1053, 2741 and 5471 passed
`compare.py` against their references. The TRS-80, dual PC, 3279, 029, COR24
and MacBook references are local-only and not on the Mac that built these, so
they were accepted with `accept_candidate.py --without-reference`, which
records the skipped comparison in `acceptance.json` (owner decision).

| Model | GLB before | GLB with AO | Atlas | Budget |
|---|---:|---:|---:|---|
| 2741 | 617 KB | 1,053 KB | 1024 | 1 MiB → 1.125 MiB |
| 1053 | | 1,069 KB | 1024 | 700 KiB → 1.125 MiB |
| 5471 | | 1,012 KB | 1024 | 700 KiB → 1.125 MiB |
| TRS-80 | | 1,433 KB | 1024 | 800 KiB → 1.5 MiB |
| Dual PC | | 1,999 KB | 1024 | 1.5 MiB → 2 MiB |
| 3279 | 349 KB | 687 KB | 1024 | none |
| 029 | 787 KB | 1,631 KB | 2048 | none |
| COR24 | | 661 KB | 1024 | none |
| MacBook | | 355 KB | 1024 | none |

The owner approved raising each budget by the measured AO cost; each new
budget in `models/comparison*.json` carries a note.

## What a viewer needs

three.js `GLTFLoader` maps `occlusionTexture` to `material.aoMap` on UV channel
1 without extra code.

- **Flat (cheapest).** `MeshBasicMaterial` supports `aoMap`. When copying
  materials, carry `aoMap` across with `color` and `map`. The flat view then
  shows the occlusion at the same cost.
- **Lit.** Keep the loaded `MeshStandardMaterial`. Add `RoomEnvironment` through
  `PMREMGenerator` as `scene.environment`, plus one `DirectionalLight` (a
  shadow is optional) and `ACESFilmicToneMapping`. AO darkens the
  environment light. `aoMapIntensity` scales it.
- model-viewer honors `occlusionTexture` already.

The preview page (`web/shading.html`, `web/shading.js`) shows all four:
flat, flat + AO, lit and lit + AO, with AO strength and exposure sliders. It
uses mouse and touch only and adds no keyboard listener.

## Publishing

`just shading-live` copies the page, vendored three.js r170 and every
accepted `work/<stem>/out/<stem>.glb`, with a trimmed report and a
`models.json` manifest, into `docs/live/` (about 11 MB). `just shading-review`
serves the same page from the newest candidates, to review before accepting.
The page sizes its cameras, key light, shadow and floor from each model's
bounds. GitHub Pages serves `docs/`
from `main` (`docs/.nojekyll` disables Jekyll). Commit `docs/live/` after
refreshing it. The footer is written at that time, matching the X_eTaL live
pages. It holds the copyright, the MIT license, the repository, the pinned
X_eTaL-extensions and X_eTaL commits, the Blender and three.js versions, the
GLB and build report, and `build(<host> <short sha> <UTC time>)`, where the sha
is this repository's HEAD when the page was assembled.

## Known limits

- Under ACES tone mapping, the lit view renders the ivory enamel slightly whiter
  than the Cycles renders.
- The AO is baked at the carrier's rest position. The carrier's own occlusion
  is correct when it moves, but its contact shadow on the platen does not
  follow it.
- Untextured meshes still export their unused original UVs. Dropping them would
  bring the GLB back near the old budget.
