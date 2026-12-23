# bob_fit: automated photo fit of parametric Bob-Pipe parts

Measures part dimensions from reference photos without hand-marked points. Bob
(`~/.local/bin/bob`, native Metal build) rebuilds a parametric `.pipe` in milliseconds.
Each photo's solved camera (from `scripts/landmark_fit/`) then projects the parts into a
z-buffered id map, with static occluders such as the keyboard in front of the EI. The
score is a two-sided chamfer distance between the model's edges and the photo's Canny
edges:

- model edges to the nearest photo edge;
- photo edges just outside the silhouette, and on the model's own faces, to the nearest
  model edge.

SciPy Powell then fits the parameters stage by stage, coarse to fine.

- `fitlib.py`: generic code. It reads `NAME = value` defaults from a pipe, builds with
  `--set`, projects with Blender-convention cameras, z-buffers, and computes edge sets,
  scores and overlays.
- `fit_ei.py`: the TRS-80 expansion interface. It sets the views, part ids, bounds and
  priors, and runs three stages:
  1. case box and offset;
  2. rounded top front edge, vents and the monitor-support plinth (two halves; the gap
     may close to one piece);
  3. openings, badge and end covers.

  `START=fit.json` warm-starts a run; `STAGES=12` runs only some of the stages.
- `trs80_ei.pipe`, `trs80_keyboard.pipe`: the parametric parts, in Blender world
  coordinates (the keyboard's y is measured from its front edge; it is offset by -0.3375).

Run it with `CAMS=<cameras.json> uv run scripts/bob_fit/fit_ei.py <out_dir>`. `CAMS` is the solved
cameras JSON (the TRS-80 landmark-fit camera export). The output is `fit.json`, `log.txt`,
and `start-<view>.jpg` / `fit-<view>.jpg`: cyan for model edges, red for photo edges, and
a darkened region above the model, which is not scored.

Rules:
- The monitor is not modelled. Edges against the region above the EI count only for
  the risers, whose top faces count as covered by the monitor.
- Always look at the overlays. A fit that snaps to keys, labels or the monitor is
  rejected, not applied.
- Results are measurements to apply in `scripts/trs80_scene.py`. Bob is not the
  production geometry.
