# Vendored copy of s5100-3D

Source: softwarewrighter/s5100-3D, commit `50ab29cf16bc67687223a7eafb5ef2eabdd186e2`
(50ab29c, "Publish the clean 5100 GLB built from e77bd0a to docs/live/5100").
The delivered GLB (docs/live/5100/ibm5100.glb there, sha256 949be864...0f5d) was
built from e77bd0a; 50ab29c differs from e77bd0a only in docs/live/5100/, so
every file below is the same at both commits. Files were copied with
`git show 50ab29c:<path>`; s5100-3D was only read, never built or changed.

That repository owns the model. Changes made here for console-3D's spot
feedback (20261222, and 20261228 with the user's approval of 2027-01-02) are offered back in
console-3D's sagas/spot-feedback-20261222/handoff/s5100-3D.md.

## Copied paths (unchanged unless marked)

- AGENTS.md, COPYRIGHT, LICENSE, README.md, justfile
- Ibm5100.xtl, Ibm5100Colors.xtl, make-ibm5100.xtl (the older X_eTaL build; the
  delivered GLB does not use them, kept for completeness)
- models/keyboard-layout.json (CHANGED; 20261228: keys 2 and 3 level and full depth), models/photo-cameras.json,
  models/photo-views.json, models/presentation-palette.json
- scripts/ibm5100_clean_scene.py (CHANGED: the Blender scene that makes the GLB;
  20261228: case rounded before the openings are cut, rounded opening corners, vents on the 10 mm edge)
- scripts/build_clean_5100.py (CHANGED: one new texture in its required list)
- scripts/make_5100_legends.py (CHANGED), scripts/presentation_colors.py,
  scripts/publish_live.py
- textures/5100-control-print.png, textures/5100-deck-strip.png,
  textures/5100-top-badge.png, textures/5100-key-legends.json,
  textures/5100-key-legends.png (CHANGED), textures/5100-gray-key-legends.png
  (CHANGED), textures/5100-switch-print.png (CHANGED)

## Added in console-3D

- console3d_build.py: runs scripts/ibm5100_clean_scene.py as
  build_clean_5100.py does (Blender on PATH, CPU, 48 samples, same flags) into
  console-3D's work/ibm5100-local/candidate-<time>/, without the s5100-3D preview
  pages (they need ../lucy-3D). `just build-5100` in console-3D runs it.
- console3d_patch_prints.py: applies the print changes to the copied PNGs
  (make_5100_legends.py needs the Linux FreeSans fonts, so it is not rerun here).
  It redraws both key-legend atlases whole (larger bold legends, Arial Bold here
  for FreeSansBold), edits the switch print, and makes the cartridge label.
- textures/5100-cartridge-label.png: new, made by console3d_patch_prints.py
  (macOS Helvetica; make_5100_legends.py draws the same with FreeSans).

## Reproduction (before any change)

The unchanged copy, built here with Blender 5.3.0 (glTF I/O 5.3.43, the same
exporter version as the delivered GLB), gave sha256 06bf8563...9cbd, not
949be864...0f5d, same size (2016724 bytes). The glTF JSON chunk is identical,
and 103 of 109 buffer views are byte-identical, including every position,
normal, index buffer and the baked ambient-occlusion JPEG. The 6 that differ
are TEXCOORD_0 arrays: 33 floats in all differ by at most 6e-8 (one float32
step), from the UV unwrap on a different platform (macOS here, Linux there).
The geometry matches.
