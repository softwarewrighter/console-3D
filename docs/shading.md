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
batching and before the glTF export. It is on only for models listed in
`BAKE_AO` (default `2741`), so other models' outputs do not change.

- Every exported mesh gets a second UV set, `ambient occlusion`, made by Smart
  UV Project and packed into one shared square atlas (12 px island margin).
  Meshes without UVs first get an empty `UVMap`, so the AO set is always
  `TEXCOORD_1`.
- Cycles bakes AO (default 1024 px, 512 samples, 0.06 m distance) with a
  temporary ground plane that is not exported, so the base darkens where it
  meets the desk.
- Static parts are baked with the moving carrier and type element hidden, so
  no occlusion is left where the carrier travels. The carrier is then baked
  with everything present.
- The atlas is saved as JPEG (`ibm2741-ao.jpg`, about 100 KB) and wired into
  each material through a `glTF Material Output` group's Occlusion input. The
  exporter writes it as `occlusionTexture` with `texCoord: 1` on 7 of the 10
  materials. Cycles renders ignore it, so the review renders are unchanged.
- Printed decals (APL key legends, model plate, column scale) get no
  occlusion. Their atlas islands are only a few texels wide, so their own AO
  turned the print near black. The first accepted bake had this problem, and
  it showed in the keyboard close-up. The surfaces under the decals carry
  the occlusion.
- `report.json` gains an `ambient_occlusion` entry that lists the decals left
  out. The build asserts that every other GLB material has an occlusion
  texture.

Overrides: `AO_SIZE`, `AO_SAMPLES`, `AO_DISTANCE`, `AO_QUALITY` (JPEG), and
`BAKE_AO=2741,5471` to bake more models.

Accepted 2026-12-14 through `compare.py` and `accept_candidate.py`. Geometry is
unchanged (same bounds, 12,666 triangles, 14 meshes). The GLB grows from
617 KB to 973 KB: the JPEG plus the second UV set. The owner raised the 2741
budget in `models/comparison-2741.json` from 700 KiB to 1 MiB for this.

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

`just shading-live` copies the page, vendored three.js r170 and the accepted
`work/ibm2741/out/ibm2741.glb` into `docs/live/`. GitHub Pages serves `docs/`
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
