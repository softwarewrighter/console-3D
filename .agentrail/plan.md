# Spot-the-differences feedback, 2026-12-22

A tester circled 22 differences in the spot app (photo beside the matched
model) and wrote a note for each. The notes are in
`spot/feedback/20261222/` (one TXT per note: model, photo id, circle in
photo pixels, note, and the GLB sha256 the tester saw). This saga fixes each
one. One step per note; notes that circle the same thing twice share a step.

## Decisions from the user (2026-12-22)

- Screens are blank on every model. Later interactive use adds text and
  graphics. Keep each screen as its own named mesh with UVs so it can be
  textured at run time; remove only the baked image.
- TRS-80 keyboard: copy the photo's stock layout and stock legends; leave off
  the add-on word-processor labels (SRT, BLK, END, WRD, LNE, PAR, PGE, TNS,
  DEL, EXC, REP, CON).
- 2741 paper: keep the paper as its own named node, hidden in the GLB, so
  sw-apl can turn it on. The spot view and live demo show no paper.

## Hard rules

- Edit only this repository (console-3D). The 1130 and 5100 models come from
  s1130-3D and s5100-3D. Never edit those repositories: steps `vendor-1130`
  and `vendor-5100` copy their sources into `external/` here, the fixes change
  that copy, and step `upstream-handoff` offers the changes back. sw-apl uses
  the 2741 and 3279 GLBs: hand over notes, do not edit it.
- Python only through `uv run` (never the system python3).
- Never name the spot app's public URL in comments or docs.
- Read `docs/plan.md` and `docs/refinement.md` before a modeling step, and use
  the less-wrong-3d skill.

## Before and after

Step `before-after-view` comes first: it keeps the models the tester saw in
`spot/baseline/20261222/` and makes the spot app show original photo | recent
model | latest model side by side. Every fix is judged in that view.

## How to work each step

1. See the note: `uv run scripts/spot_feedback_crop.py spot/feedback/20261222/<stamp>.txt`
   writes `work/feedback/<stamp>.png` (photo, recent model and latest model
   around the circle, the circle drawn on each). The full photo is
   `spot/web/data/<model>/<photo>-photo.jpg`.
2. Generalize: fix the same kind of mistake in related parts of the model,
   and in other models where it obviously applies (the user asked for this).
3. Build a candidate: `uv run scripts/build.py <model> --device METAL --candidate-only`.
4. Compare: `BLENDER_DEVICE=METAL uv run scripts/compare.py --model <model> --candidate <glb> --label <slug>`.
   Accept only a passing candidate: `uv run scripts/accept_candidate.py <comparison.json> --reason "<note>"`.
5. Re-render the matched view: `uv run scripts/spot_render.py <model>`, then
   rerun the crop and check the circle now agrees with the photo. If a step
   moves or resizes something the camera frames, refit the camera in
   `spot/comparisons.json`.
6. Complete the step with a summary naming the note's stamp and the new GLB
   sha256.

Steps for one model can share a single candidate build, but each step is
checked against its own circle before it is completed.

## Finish

The last steps offer the 1130 and 5100 changes upstream, publish
(`just shading-live`, `rm -rf docs/spot && just spot-publish`, commit, push,
confirm Pages serves the new sha256), write the sw-apl hand-off, and hold a
retro.
