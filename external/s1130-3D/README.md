# IBM 1130 Computing System -- 3D Models in X_eTaL & Blender

![Photorealistic IBM 1130 3D model](images/s1130-3D-photoish.jpg)

*Photorealistic interpretation of the Blender output, generated with Nano Banana 2.1.*

---

## Introduction

This project creates accurate 3D models and renders of the classic **IBM 1130 Computing System** (specifically the **IBM 1131 Central Processing Unit** desk console) using **X_eTaL** code driving **Blender** via `../X_eTaL` and `../X_eTaL-extensions` (`Blender.xtl` and `Bpy.xtl`).

The goals of this project are two-fold:
1. **Interactive UI & Simulation**: To produce high-quality, physically proportioned 3D assets (`.glb`, `.blend`, `.obj`) with individually named semantic parts (switches, buttons, indicator lights, platen, disk bay) suitable for interactive web/WebGL simulators, educational tools, and retrocomputing projects.
2. **Dogfooding X_eTaL**: To stress-test and showcase the capabilities of the X_eTaL array programming language and its Blender batch-automation extension pipeline on a non-trivial, multi-part hardware assembly.

---

## Overview

The 3D model is constructed from scanned IBM service manual diagrams (`1130-diagrams/`) and preserved hardware photographs (including the Computer History Museum, VCF, and University archives).

![IBM 1130 3D Model Render](images/ibm1130-3d-render.png)

*The rendered 3D model generated directly by X_eTaL driving Blender 5.1.*

### Physical Proportions & Scale
- **Width**: 58.5 inches (1.486 m)
- **Depth**: 29.0 inches (0.737 m)
- **Desk Height**: 29.1 inches (0.740 m)
- **Total Height**: 44.1 inches (1.121 m) to the top of the elevated display panel

### Semantic Component Hierarchy (439 Parts, 11,888 Triangles)
Every component is grouped and named for easy programmatic access:

- **Desk & Cabinet Frame**:
  - Right pedestal housing electronics with the signature vibrant **IBM Royal Blue** front service door (`#0a338a`), plain, with an IBM badge near its upper right.
  - Two-part desk top: a flat **gray rear shelf** under the printer and display posts, and a full-width **cream front panel** sloping down 11 degrees toward the operator, with a cutout in which the keyboard panel sits flush.
  - Left section: the white top is cantilevered over a shallow knee space (no full-depth left side), supported by a dark box set back under the printer shelf and running down to a recessed plinth on the floor; 2 industrial swivel caster wheels under the right pedestal.
- **Flush Console Keyboard Panel** (a dark panel set flush into the sloping front panel of the desk top, with a light margin around it):
  - **Status Indicator Panel** (left): a 2 x 4 block of colored keys, gray, teal, maroon and olive as in the CHM photos (`ALARM`, `SPARE`, `DISK UNLOCK`, `DISK READY`, `RUN`, `PARITY CHECK`, `K.B. SELECT`, `FORMS CHECK`).
  - **Data Input Keyboard** (center): 44 sculpted typewriter keycaps + space bar arranged in authentic IBM 029 / Selectric key layout with light gray keytops, blue function keys at both ends, and a blue space bar.
  - **Control Switch Panel** (right): 8 rectangular pushbuttons in 2 columns, two raised white switches at the back, then green, red-orange, red and blue (`POWER`, `CONSOLE KEYBOARD`, `PROGRAM START`, `IMM STOP`, `PROGRAM STOP`, `RESET`, `LOAD IAR`, `PROGRAM LOAD`).
- **Console Printer** (IBM Selectric / 1053 base):
  - Light gray casing with a black front; rubber platen cylinder, blue knurled platen knobs standing out from both end faces, carriage guide rails, typeball carrier mechanism, and smoked transparent acrylic paper deflector / dust hood.
  - **16 Console Data Bit Switches** (bits 0 to 15) with individual chrome bat toggle levers along the front apron.
- **Elevated Console Display Panel**:
  - A long, low, deep box (0.72 m wide, 0.126 m high, 0.115 m deep) mounted above and behind the printer on twin steel riser posts.
  - **IBM 1130 Computing System** nameplate: a white sign standing on the top left of the display, a black IBM block and black 1130 lettering.
  - Three-part face: a black lamp field between light end panels; the left end carries the Emergency Power Off (**EPO**) circular bezel with bright red pull switch, the right end the mode switch.
  - Fluted **Rotary Mode Switch** on the right with 7 indexed positions (`Int Run`, `Run`, `SI`, `Disp`, `Load`, `SS`, `SMC`).
  - **6 Register Rows** with alternating light and dark gray 4-bit nibble background bands and warm glowing incandescent amber indicator lamps (`IAR`, `SAR`, `SBR`, `AFR`, `ACC`, `EXT`).
  - Center and right timing lights (`T0`–`T7`), cycle controls, operation register, interrupt levels, and cycle counters.
- **IBM 2315 Single Disk Storage Bay**:
  - Front-loading 2315 disk drive recessed below the right-hand service tabletop, with a vertical cartridge door, central spindle mechanism, and alignment rails.
  - Smoked transparent acrylic hinged door with chrome pull handle.
  - Front drive on/off switch and ready lamp.
  - Rear ledge **CE Switch Panel** (6 switches: `Lamp Test`, `Parity Run`, `Storage Load`, `Interrupt Delay`, `No-Stor Load Cycle`, `Display Storage`) and dual circular **Customer Use** & **CE Elapsed Time Meters**.

---

## Source Files (X_eTaL)

- [`Ibm1130Colors.xtl`](file:///Users/mike/github/softwarewrighter/s1130-3D/Ibm1130Colors.xtl) -- Color palette and PBR material definitions.
- [`Ibm1130Desk.xtl`](file:///Users/mike/github/softwarewrighter/s1130-3D/Ibm1130Desk.xtl) -- Desk enclosure, pedestal, plain blue door with IBM badge, cantilevered left top over a set-back printer pedestal box, tabletop, and casters.
- [`Ibm1130Keyboard.xtl`](file:///Users/mike/github/softwarewrighter/s1130-3D/Ibm1130Keyboard.xtl) -- Flush keyboard panel with status lamps, typewriter keys, and control switches.
- [`Ibm1130Printer.xtl`](file:///Users/mike/github/softwarewrighter/s1130-3D/Ibm1130Printer.xtl) -- Selectric printer with platen, knobs, typeball carriage, cover, and 16 bit toggle switches.
- [`Ibm1130DisplayPanel.xtl`](file:///Users/mike/github/softwarewrighter/s1130-3D/Ibm1130DisplayPanel.xtl) -- Elevated display console, badge, EPO, rotary switch, register nibble bands, and lamps.
- [`Ibm1130DiskDrive.xtl`](file:///Users/mike/github/softwarewrighter/s1130-3D/Ibm1130DiskDrive.xtl) -- front-loading 2315 disk drive, cartridge door, spindle, CE switches, and meters.
- [`Ibm1130.xtl`](file:///Users/mike/github/softwarewrighter/s1130-3D/Ibm1130.xtl) -- Master assembly connecting all 439 semantic parts, studio lighting, PBR materials, and 5 camera rigs.
- [`make-ibm1130.xtl`](file:///Users/mike/github/softwarewrighter/s1130-3D/make-ibm1130.xtl) -- Main executable driver that generates scripts, runs Blender in batch mode, exports assets, renders PNGs, and writes the web viewer.
- [`justfile`](file:///Users/mike/github/softwarewrighter/s1130-3D/justfile) -- Task runner recipes.

---

## Build and Usage Instructions

### Prerequisites
- [Blender](https://www.blender.org/) 5.x installed (`/Applications/Blender.app` on macOS or on `PATH`).
- The `xetal-x` binary built in `../X_eTaL-extensions`.
- [just](https://github.com/casey/just) command runner (optional, but recommended).

### 1. Build Model, Export Formats & Render Stills
Run the driver script with `just`:

```bash
just render
```

Or execute directly with `xetal-x`:

```bash
XETAL_PATH="../X_eTaL-extensions/extensions/blender/lib:." ../X_eTaL-extensions/target/debug/xetal-x --ext ../X_eTaL-extensions/extensions run make-ibm1130.xtl
```

### 2. View in Interactive 3D Web Viewer
Start the generated Google `<model-viewer>` app with the convenience recipe:

```bash
just view-serve
```

This serves [`work/ibm1130/out/index.html`](file:///Users/mike/github/softwarewrighter/s1130-3D/work/ibm1130/out/index.html) over HTTP at `http://127.0.0.1:5823/`, then opens it in your browser. Keep the terminal open while viewing and press Ctrl-C to stop the server. You can also run `just serve` in one terminal and `just view` in another. HTTP is required because browsers block the `.glb` fetch when the page is opened directly as `file://`.

Use mouse drag to orbit, right-drag to pan, and the scroll wheel or trackpad to zoom. The viewer also provides explicit **Zoom In** and **Zoom Out** buttons for close inspection. Keyboard controls are `W`/`S` to zoom, `A`/`D` or left/right arrows to orbit horizontally, up/down arrows to orbit vertically, `I`/`K` to pan up/down, Space to toggle auto-rotate, and `R` to reset the overview. The **Pause Rotation** button toggles auto-rotate visibly.

The disk/CE area is modeled with a hinged right-hand tabletop/service hatch, recessed CE controls, and a front-loading cartridge mechanism hidden behind the closed blue front cover. The **Open Service Hatch** button toggles the tabletop between its closed and nearly 90-degree open views.

### 3. Generated Files (`work/ibm1130/out/`)
- **`ibm1130.glb`**: Binary glTF 2.0 (1.1 MB) containing all 439 named parts, materials, and hierarchy.
- **`ibm1130.blend`**: Native Blender scene with cameras, materials, and lights.
- **`ibm1130.obj` / `ibm1130.mtl`**: Standard Wavefront OBJ and MTL files.
- **Rendered Multi-Camera PNGs**:
  - `overview.png`: 3/4 perspective system overview.
  - `operator.png`: First-person seated operator cockpit viewpoint.
  - `display.png`: Telephoto close-up of registers, nibble bands, and indicator lights.
  - `keyboard.png`: Close-up of typewriter keybed, status jewels, and pushbuttons.
  - `disk.png`: Close-up of the 2315 disk drive bay and CE switch console.
- **`report.txt`**: Complete mesh and object validation report.

---

## Copyright and License

Copyright (c) 2026 Michael A. Wright

Licensed under the MIT License. See [LICENSE](LICENSE) and [COPYRIGHT](COPYRIGHT) for details.
