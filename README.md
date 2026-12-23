# Procedural Equipment Studies — Consoles, Computers & Electronics

### [Live demo: softwarewrighter.github.io/console-3D/live](https://softwarewrighter.github.io/console-3D/live/)

[<img src="images/live-all-models.jpg" width="640" alt="All nine models, rendered from the current builds: IBM 2741, 1053, 5471, 3279 and 029, the dual-monitor IBM PC, TRS-80 Model I, COR24-TB board and MacBook Pro">](https://softwarewrighter.github.io/console-3D/live/)

**Three machines. One remarkable mechanism.** Compact procedural models of the
**IBM 1053 console (used on IBM 1130/1800 systems)**, **IBM 2741 APL terminal**, and **IBM 5471 System/3
printer-keyboard**, built around shared Selectric construction helpers. A fourth
study reconstructs the **TRS-80 Model I** keyboard/CPU, expansion interface,
CRT monitor, and upright mini-disk drive. A fifth study adds an **IBM PC with two
green CRT monitors**, dual disk drives, and a detached keyboard. Four further
studies cover the **IBM 3279 graphics terminal**, **IBM 029 keypunch**,
**COR24-TB development board**, and **MacBook Pro M1 Max**.

The models are authored through X_eTaL's Blender extension and detailed Python
construction helpers. They export Blender, glTF, OBJ, and matched validation
renders. The preview includes model switching, original reference images, and
paired comparison viewers for the supplied dense reference GLBs.

## New equipment candidates

Four additional procedural studies—IBM 3279, IBM 029, COR24-TB and MacBook Pro—
have a separate local index at `/new-models.html` on the preview server. These
are candidates under refinement; the 029 has received additional photo-based
corrections. See [build commands, provenance and limitations](docs/equipment-previews.md).

## View the models on GitHub

The Blender renders below can be viewed directly on GitHub:

- [Dual-monitor IBM PC render](images/pcdual-render.png)
- [TRS-80 Model I render](images/trs80-render.png)
- [IBM 1053 render](images/ibm1053-render.png)
- [IBM 2741 render](images/ibm2741-render.png)
- [IBM 5471 render](images/ibm5471-render.png)
- [IBM 3279 render](images/ibm3279-render.png)
- [IBM 029 render](images/ibm029-render.png)
- [COR24-TB render](images/cor24-render.png)
- [MacBook Pro render](images/macbook-render.png)

## Live 3D demo

### [softwarewrighter.github.io/console-3D/live](https://softwarewrighter.github.io/console-3D/live/)

All nine models in the browser with baked ambient occlusion: the IBM 2741,
1053, 5471, 3279 and 029, the dual-monitor IBM PC, the TRS-80 Model I, the
COR24-TB board and the MacBook Pro. Each is the same GLB in flat, flat + AO,
lit and lit + AO shading. Pick a model, orbit, zoom, and adjust AO strength
and exposure. See [docs/shading.md](docs/shading.md) for the bake and what a viewer
needs to show it.

Open a model directly: [IBM 2741](https://softwarewrighter.github.io/console-3D/live/?model=2741) · [IBM 1053](https://softwarewrighter.github.io/console-3D/live/?model=1053) · [IBM 5471](https://softwarewrighter.github.io/console-3D/live/?model=5471) · [IBM 3279](https://softwarewrighter.github.io/console-3D/live/?model=3279) · [IBM 029](https://softwarewrighter.github.io/console-3D/live/?model=029) · [IBM PC, two monitors](https://softwarewrighter.github.io/console-3D/live/?model=pcdual) · [TRS-80 Model I](https://softwarewrighter.github.io/console-3D/live/?model=trs80) · [COR24-TB](https://softwarewrighter.github.io/console-3D/live/?model=cor24) · [MacBook Pro M1 Max](https://softwarewrighter.github.io/console-3D/live/?model=macbook).

[<img src="images/live-2741-shading.jpg" width="720" alt="The live demo page: the model buttons and four shading buttons above the IBM 2741, lit, with baked ambient occlusion and a soft shadow">](https://softwarewrighter.github.io/console-3D/live/)

[<img src="images/live-2741-flat-vs-ao.jpg" width="720" alt="The 2741 keyboard from the same camera: flat base color on the left, where the deck and keys merge; flat with baked ambient occlusion on the right, where the deck curve, key gaps and well read clearly">](https://softwarewrighter.github.io/console-3D/live/?mode=flatAO)

The full interactive viewer and comparison pages are not deployed. They run
from generated build output, and GitHub's repository view shows their source
rather than running them.

## Run the interactive preview locally

After building the models, assemble the additional equipment pages and start
the preview server:

```sh
python3 scripts/publish_equipment_previews.py
just view-serve     # assemble and serve existing output on port 5803
just view          # open the configured interactive Chromium window
```

Open these paths on your preview server:

```text
http://localhost:5803/                         Five console/computer models
http://localhost:5803/?model=pcdual            Dual-monitor IBM PC
http://localhost:5803/?model=trs80             TRS-80 Model I
http://localhost:5803/new-models.html          Four additional equipment studies
http://localhost:5803/equipment.html?model=3279    IBM 3279
http://localhost:5803/equipment.html?model=029     IBM 029
http://localhost:5803/equipment.html?model=cor24   COR24-TB
http://localhost:5803/equipment.html?model=macbook MacBook Pro
http://localhost:5803/029-comparison/          029 photo / old / corrected model
http://localhost:5803/compare.html             IBM 1053 comparison
http://localhost:5803/compare.html?model=2741  IBM 2741 comparison
http://localhost:5803/compare.html?model=5471  IBM 5471 comparison
http://localhost:5803/compare.html?model=trs80 TRS-80 comparison (local reference required)
```

For another computer on the same network, replace `localhost` with the server's
LAN address. The server binds to all interfaces. The supplied TRS-80 reference GLB
stays local and is not included in Git.

The Linux launcher uses Lucy's verified dedicated Chromium profile and explicit
`--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader` flags. Use
`just view` to apply that configuration; opening a URL in another Chromium
instance does not apply launch flags. Render-only mode is available with
`?renders=1` on the main preview.

Drag either model in a comparison to orbit both. The 1053 viewer can show the
full reference console or its diagnostic printer region. The 5471 viewer can
show the original underside anomalies or the diagnostic body region excluding
those artifacts. Production geometry is rebuilt, not extracted from those cuts.

## Animate the shared mechanism

With the preview server running, open `http://localhost:5803/animate.html?model=2741`
for the 2741, 1053, or 5471. Apply tilt and rotation, advance, backspace, or return
the carrier using buttons, editable JSON commands, or `window.selectric`.
See [docs/animation.md](docs/animation.md) for the API, rig hierarchy, and limits.

```js
await selectric.select({tilt: 12, rotate: 65});
await selectric.advance(5);
await selectric.backspace(2);
await selectric.carriageReturn();
```

## Current models

The five established studies and four candidate studies are shown below.
Candidate geometry and dimensions remain provisional.

| Model | Production meshes | Triangles | GLB | Principal evidence |
|---|---:|---:|---:|---|
| IBM 1053 / 1131 installation | 33 | 12,598 | 604 KiB | Two original console photographs and supplied full-console GLB |
| IBM 2741 APL terminal | 14 | 12,666 | 602 KiB | Museum photograph and supplied loaded-paper GLB |
| IBM 5471 System/3 console | 14 | 11,816 | 561 KiB | Supplied GLB plus IBM Components Reference Figures 8-1 and 8-2 |
| TRS-80 Model I system | 34 | 14,862 | 695 KiB | Supplied photograph and dense GLB, Museums Victoria component dimensions |
| IBM PC / dual CRT workstation | 27 | 25,024 | 1,098 KiB | Supplied photo and local dense GLB; provisional 5150-style envelope |

| IBM 3279 graphics terminal (candidate) | 20 | 6,806 | 337 KiB | Supplied photograph and dense GLB; provisional dimensions |
| IBM 029 keypunch (candidate) | 33 | 17,304 | 768 KiB | Columbia photographs/manual scans and supplied dense GLB |
| COR24-TB development board (candidate) | 17 | 4,498 | 394 KiB | Supplied board photograph and dense GLB; inferred dimensions |
| MacBook Pro M1 Max (candidate) | 10 | 2,678 | 196 KiB | Supplied photograph and dense GLB; provisional 16-inch envelope |

Candidate counts describe the pictured builds; generated reports record each revision.

### IBM 1053

![Blender render of the IBM 1053 console printer in its IBM 1130 arrangement](images/ibm1053-render.png)

The printer-only assembly retains the sixteen data switches, three blue printer
controls, position scale, clear formed cover, platen, knobs, and type element.
Its elevated 1130 indicator display and lower keyboard are excluded. Refinement
replaced the tall shoulder with a low shell and thin cover ledge, corrected the
panel frame, made printed legends readable, and reduced hundreds of primitive
nodes to compact static assemblies. The incidental orange sticker from the first
photo is excluded.

This model depicts the IBM 1130 arrangement, with data toggle switches on the
printer’s front cover. The IBM 1800 also used the 1053, but its toggle switches
were on the system’s large panel rather than the printer cover.

### IBM 2741

![Blender render of the IBM 2741 APL terminal with loaded paper](images/ibm2741-render.png)

The desktop APL terminal has a low rounded enclosure, sculpted keycaps with a
shared print atlas, separate operator controls, exposed mechanism, and loaded
paper. Reference comparisons corrected the earlier tall enclosure and oversized
keyboard field. The type element is now positioned inside the printer well.
The complete desk-terminal configuration in IBM's OEM manual is separate from
this desktop model.

### IBM 5471

![Blender render of the IBM 5471 System/3 printer-keyboard console](images/ibm5471-render.png)

The System/3 console has its own rounded enclosure, keyboard, dark carrier scale,
right-hand request keys and status windows, side platen knob, and clear paper
deflector. Its clean lower case follows the user's correction and IBM's
illustration. The dense reference's hanging underside is not modeled as hardware.
The 44 graphic-key positions and separate controls follow Figure 8-2; the 2741's
APL keyboard is not reused as a 5471 keyboard.

### TRS-80 Model I

![Blender render of the TRS-80 Model I keyboard CPU, expansion interface, CRT display, and disk drive](images/trs80-render.png)

Four separate assemblies reproduce the supplied silver-and-black desktop system.
The model includes a sloping CPU case, 53 sculpted keys with a shared legend atlas,
expansion-interface covers and vents, deep rounded CRT bezel and curved blank
screen, monitor controls, upright disk enclosure and latch, ribbon cable, and
signal cables. The user's 5471 connection belongs at the expansion interface;
the unpictured adapter and internal circuitry are not modeled.

Keyboard and monitor envelopes use museum dimensions. Expansion shelf geometry,
exact key spacing, drive fittings, and unseen rear details remain provisional.
The monitor now has a rounded, sloping roof derived from the dense reference.
The front and overview presentation renders use perspective cameras; matched
orthographic views are retained for geometry comparison.
See [TRS-80 evidence and refinement notes](docs/trs80.md). The supplied 286,564-triangle reference is used locally in the paired comparison
viewer and is deliberately excluded from Git. To reproduce that optional
comparison, place your copy at `references/trs80-reference.glb`. The procedural
model builds without it.

### Dual-monitor IBM PC

![Compact Blender render of the dual-monitor IBM PC workstation](images/pcdual-render.png)

The first pass includes two green CRTs at different heights, the dual-drive
system unit, a detached 83-cap keyboard, and interconnect cables. The original
photo is the appearance reference; the dense reconstruction is a shape aid and
remains untracked. Exact lettering is deferred by request. Keyboard outlines,
monitor angle/offset and unseen fittings remain provisional.
See [PC evidence and comparison notes](docs/pcdual.md).

### IBM 3279 graphics terminal (candidate)

![Our procedural Blender render of the IBM 3279 terminal and detached keyboard](images/ibm3279-render.png)

A deep beige cabinet surrounds a dark rounded bezel and curved color screen,
with controls, vents, pedestal, and separate keyboard. Screen graphics are
reconstructed artwork. Scale, keyboard proportions, and rear fittings remain
provisional.

### IBM 029 keypunch (candidate)

![Our corrected procedural Blender render of the IBM 029 keypunch desk](images/ibm029-render.png)

The corrected study includes separate card hoppers, an open card route, a raked
program window, and a detached keyboard pod with a lower, backward-sloping switch
panel. A shallow rear cabinet leaves three quarters of the nominal tabletop depth
open below for the operator's legs; a visible gap separates the keyboard and main
housing. These clearances are modeling choices based on the photographs, not
verified factory measurements. See [029 evidence and refinement plan](docs/029-plan.md).
The local `/029-comparison/` page compares photographs, the earlier model, and
this corrected model using fixed cameras.

### COR24-TB development board (candidate)

![Our procedural Blender render of the COR24-TB development board](images/cor24-render.png)

The board includes FPGA and SRAM packages, leads, USB connector, switches,
passives, headers, and reconstructed silkscreen and trace artwork. Board dimensions
are inferred; the trace artwork is an appearance study, not manufacturing data.

### MacBook Pro M1 Max (candidate)

![Our procedural Blender render of an open MacBook Pro M1 Max](images/macbook-render.png)

The laptop study includes a rounded metal base, display, hinge, keyboard,
trackpad, speaker grilles, and ports. The 16-inch envelope, exact variant, lid
angle, port layout, and lettering remain provisional. See [equipment build and
validation notes](docs/equipment-previews.md) for all four candidate studies.

Physical shell dimensions, some small details, and unseen rear fittings remain
provisional. Dense reconstructions are comparison aids rather than measurement
authorities. See [reference provenance](references/README.md) and
[remaining refinements](docs/refinement.md).

## Build

Requires Blender 5.x, Python 3, Git, Rust/Cargo for dependency setup, and optionally
`just`. The inspection viewer reuses `../lucy-3D/shared`; set `LUCY_SHARED_ROOT`
if that checkout is elsewhere.

```sh
just setup          # local ./X_eTaL-extensions and its pinned X_eTaL runtime
just render-gpu     # all nine models with OptiX
just render         # all nine models with CPU
just render-1053
just render-trs80
just render-pcdual
just render-2741
just render-5471
python3 scripts/build.py 029 --device OPTIX --candidate-only
# Other candidate IDs: 3279, cor24, macbook
python3 scripts/publish_equipment_previews.py
just viewer         # rebuild preview from existing passing outputs
```

`EXTENSIONS_COMMIT` pins the extensions revision, whose `XETAL_COMMIT` pins the
core. Setup builds release `xetal-x` and the Blender native package. Override
`XETAL_EXTENSIONS_ROOT`, `XETAL_BIN`, or `BLENDER_BIN` as needed.

For another device or explicit timeout:

```sh
python3 scripts/build.py 2741 --device CUDA --timeout 900
```

`RENDER_SAMPLES` overrides 32 Cycles samples. `CONSOLE_FONT` can select a font for
remaining geometry labels. Printed textures are committed; optional regeneration
uses `uv run scripts/make_decals.py` and the documented GNU FreeFont files.

Established outputs live in `work/ibmMODEL/out/`; additional equipment candidates
live in `work/<stem>/candidate-TIMESTAMP/`. Each build directory contains the `.blend`, `.glb`, `.obj`/`.mtl`, six PNG
views, generation/Blender logs, and `report.json`. Reports include physical-model
bounds, logical parts, meshes, triangles, draw calls, bytes, and GLB round-trip
checks. `work/preview/` contains the assembled inspection pages and downloads.
Generated files are ignored by Git; previous outputs and failed candidates are
retained under `work/`.

## Modeling tools: Blender → Forma → Sculta → Bob

The models here were built with Blender, and newer, faster agent-oriented
engines now sit beside it:

1. **[Blender](https://www.blender.org/)**
   ([source](https://projects.blender.org/blender/blender)): the production
   pipeline. X_eTaL definitions generate Blender Python, Blender builds and
   validates each GLB, and Cycles renders the README images and the
   spot-the-differences comparisons. A build takes about a minute, and a
   comparison render about 10 s per view.
2. **Forma** (`forma`, `Forma-Pipe`, `*.forma`; github.com/wrong-nebula/forma,
   now redirecting to Sculta): a small pure-Rust headless modeler for AI agents,
   driven by a short declarative pipe language
   (`box(...) | bevel(...) | cut(...)`). It builds watertight solids in
   milliseconds. It was explored in
   [try-3D-modelling-engines](https://github.com/softwarewrighter/try-3D-modelling-engines)
   (first named try-forma, then try-sculta).
3. **[Sculta](https://github.com/wrong-nebula/sculta)**: Forma renamed
   (2026-12-15), with `Sculta-Pipe` and `*.sculta` scripts. The models in
   [try-3D-modelling-engines](https://github.com/softwarewrighter/try-3D-modelling-engines)
   ([live](https://softwarewrighter.github.io/try-3D-modelling-engines/))
   build unchanged after the rename.
4. **[Bob](https://github.com/Bndrwe/bob)**: a Sculta-Pipe compatible modeling,
   lighting and rendering engine with a path tracer. Its
   [macOS build](https://github.com/Bndrwe/bob/tree/main/tools/metal) runs on
   Metal. This repo uses it in two places:
   - [`scripts/bob_fit/`](scripts/bob_fit/README.md) fits a parametric Bob
     model to the reference photos automatically. One build-and-score pass
     against three photos takes about 0.14 s, against about a minute for a
     Blender build.
   - `scripts/spot_bob.py` renders every comparison view with Bob from the
     GLB, using the same camera as the photo.

Blender stays the source of the published models. Bob is used where
iteration speed matters: fitting dimensions to photos, and fast previews.

### Bob renders

The same GLBs rendered by Bob on Metal, about 5 s each at 128 samples
(`just readme-bob <model> <view>`). Bob's Metal backend has no UV textures,
so labels and key legends are rebuilt as geometry in up to 8 colours.

<img src="images/bob/2741-bob.jpg" width="240" alt="Bob render of the IBM 2741 terminal"> <img src="images/bob/029-bob.jpg" width="240" alt="Bob render of the IBM 029 keypunch"> <img src="images/bob/1053-bob.jpg" width="240" alt="Bob render of the IBM 1053 console printer"> <img src="images/bob/5471-bob.jpg" width="240" alt="Bob render of the IBM 5471 printer-keyboard"> <img src="images/bob/1130-bob.jpg" width="240" alt="Bob render of the IBM 1130 console">
<img src="images/bob/3279-bob.jpg" width="240" alt="Bob render of the IBM 3279 terminal and keyboard"> <img src="images/bob/5100-bob.jpg" width="240" alt="Bob render of the IBM 5100 portable computer"> <img src="images/bob/cor24-bob.jpg" width="240" alt="Bob render of the COR24-TB board">
<img src="images/bob/pcdual-bob.jpg" width="240" alt="Bob render of the dual-monitor IBM PC"> <img src="images/bob/trs80-bob.jpg" width="240" alt="Bob render of the TRS-80 Model I">

## Reference-driven refinement

Read [less-worse.md](less-worse.md), the requested reusable feedback loop, and the
local [less-wrong-3d skill](skills/less-wrong-3d/SKILL.md), copied from Lucy at the
user's request. [docs/plan.md](docs/plan.md) records checkpoints and
[docs/iterations.md](docs/iterations.md) records evidence and accepted/rejected
passes.

```sh
python3 scripts/build.py 1053 --device OPTIX --candidate-only
python3 scripts/compare.py --candidate work/ibm1053/candidate-TIMESTAMP/ibm1053.glb --label feature
python3 scripts/accept_candidate.py work/comparisons/RUN/comparison.json --reason 'Feature, evidence, measurement, remaining mismatch'
```

Use `--model 2741` or `--model 5471` with `compare.py` for the other models.
The comparison manifests in `models/` lock alignment, region, cameras, and asset
budget. Matched sheets contain reference, candidate, and silhouette differences.
Acceptance verifies asset/configuration hashes, artifacts, round-trip success,
and budget; visual review of all views remains required.

The 1053's five-view silhouette overlap improved from approximately
`0.77 / 0.67 / 0.68 / 0.67 / 0.54` to `0.88 / 0.84 / 0.86 / 0.87 / 0.72`.
The 2741 improved from `0.85 / 0.73 / 0.76 / 0.85 / 0.70` to
`0.94 / 0.88 / 0.90 / 0.92 / 0.84`. These are diagnostics of agreement with the
chosen reference masks, not historical-accuracy percentages; crop remnants,
transparency, and reconstruction errors affect them.

## Source organization

- `Ibm1053.xtl`, `Ibm2741.xtl`, `Ibm5471.xtl` — separate X_eTaL definitions.
- `make-ibmMODEL.xtl` — generate Blender scripts through `Blender.xtl`/`Bpy.xtl`.
- `scripts/console_scene.py` — common Selectric mechanism, distinct cases and
  controls, materials, compaction, rendering, and GLB validation.
- `models/*-keyboard.json`, `textures/` — keyboard layouts and small print atlases.
- `scripts/build.py`, `compare.py`, `accept_candidate.py` — build/review/promotion.
- `scripts/keypunch_scene.py`, `equipment_scene.py` — 029 and other candidate geometry.
- `web/`, `scripts/make_preview.py` — five-model and paired-reference viewers.
- `scripts/publish_equipment_previews.py` — four-candidate index and equipment viewers.
- `scripts/make_029_comparison.py` — photo / earlier / corrected 029 comparison.
- `scripts/check_preview.py`, `check_comparison.py` — real browser loading,
  controls, synchronized rotation, mobile layout, and console checks.

Author in meters, Blender Z-up, front −Y, right +X. Convert only at the viewer
boundary: `(x, y, z) → (x, z, −y)`. Shared viewer controls are W/S zoom, A/D or
left/right orbit, up/down elevation, I/K pan, Space rotation, and R reset. Reuse
Lucy's one input handler rather than adding listeners per model.

## Copyright and license

Copyright (c) 2026 Michael A. Wright. Project code is MIT licensed; see
[LICENSE](LICENSE) and [COPYRIGHT](COPYRIGHT). External photographs, manual scans,
and user-supplied reference models retain their own rights. Credits and exact
source paths are in [references/README.md](references/README.md).
