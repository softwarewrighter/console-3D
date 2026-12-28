# Refinement and acceptance

The models target original photos, user-supplied dense reconstructions, and IBM
illustrations. The current workflow is in [../less-worse.md](../less-worse.md).
Absolute enclosure scale remains inferred.

Use meters, Z-up, front −Y, right +X. The preview converts to glTF Y-up once:
`(x,y,z) → (x,z,−y)`. Shared input handling remains in Lucy.

For each change:

1. Name a feature, reference, and measurable acceptance criterion.
2. Match the reference camera before judging geometry. Keep camera, exposure,
   lighting, and render samples fixed between candidates.
3. Compare front, left, right, and top views. Check that related parts remain
   attached under rotation in the exported GLB.
4. Review the fresh report and Blender log. A normal process exit, complete
   artifacts, and successful GLB round-trip are required but do not prove fidelity.
5. Keep improvements without regressions; retain the previous passing output.

## Measuring against photos: the landmark fit

Side-by-side panes and fitted-to-the-model cameras hide errors of several
centimetres: a camera matched to a wrong model absorbs the model's errors. So
shape is measured, not judged by eye (`scripts/landmark_fit/`):

1. List the model's named 3D landmarks (corners of major parts) in
   `<model>/points.py`, from part bounds (`nodes.py <glb>`).
2. For each photo, read those landmarks' pixels from zoomed, gridded crops
   (`grid.py`) into `<model>/obs.py`. Use every photo of the subject, private
   ones included; points seen in two or more photos are the reliable ones.
3. `solve.py` fits every photo's camera (pose, focal, lens distortion) and
   per-part shifts and scales together, the base fixed as reference, with
   small-change priors. It reports the error per photo before and after.
4. `deltas.py` gives each landmark's move in mm and draws overlays (green
   measured, red current, cyan corrected). Fix every part over about 1 cm in
   one build; put the solved cameras (`EXPORT=...`, `KW=10000`) in
   `spot/comparisons.json` as `exact` cameras.
5. After the rebuild, update `points.py` and re-solve: the mean error per
   photo is the acceptance number. Check `overlay.py` (photo vs render edges
   and a 50/50 blend) for what the landmarks do not cover.

User notes remain the backstop for colour, material and missing parts.

## Edge-walk audit

`scripts/edge_audit/` walks every comparison photo's edges against the model
rendered from the same camera and writes the disagreements as a backlog:

    uv run scripts/edge_audit/audit.py 029 [lcm waelder] [--glb PATH] [--no-cache]
    uv run scripts/edge_audit/audit.py 029 --since work/audit/029/<run> [--batch NN]

- `render_ids.py` (Blender, via `gpu_slot.py`) renders flat part ids
  (one id per welded island, named from the mesh's `semantic_parts`), view
  depth, true normals and a shaded image, cached under `work/audit/<model>/cache`.
- Cameras are locked: a comparison with an `exact` camera is used as is, never
  refined per run, so items keep their place from run to run. The residual
  similarity fit of model edges to photo edges is reported per view (shift,
  rotation, scale) with a warning over 3 px: part of the model is misplaced,
  or the camera needs a landmark re-solve. `--refine-camera` restores the old
  per-run refine (pose and focal against the photo edges); `--cameras FILE`
  (`{view: exact}`) audits an older GLB with the cameras of its time. The 029
  cameras are solved on the cabinet's outer corners only (EXIF focal, k1 0);
  see `spot/comparisons.json`.
- The walk: model edges (id, depth, crease, material boundaries) and photo
  Canny edges are linked into contours, split at corners, and sampled every
  4 px; each sample searches +-24 px along its normal for a compatible edge,
  with a sliding consensus along the contour. Bad runs become `offset`,
  `extra` (model edge, no photo edge), `missing` (photo edge, no model
  edge), `angle` or `corner` segments, converted to mm with depth and focal.
- Output in `work/audit/<model>/<YYYYMMDD-HHMM>/`: `backlog.json`,
  `report.md`/`report.html` (hotspots, then items, by severity),
  `items/*.jpg` (photo | model | overlay: red photo edges, cyan model edges,
  green arrows model to photo, magenta x extra, orange x missing),
  `views/*-walk.jpg`, `batches/NN-<category>.md` with `batches.json`, and
  `cameras.md`.

Acting on it: take one batch (3-5 items of one category: cabinet, card bed,
hopper-feed, punch station, read station, stacker, program unit, keyboard,
desk). Each brief gives the part, its line in the scene script, class, mm
and the single model axis that best explains the move, views, crops and
photo evidence, plus an acceptance line. Fix it in one pass, build,
`spot_render.py`, then `--since <that run> --batch NN`: it reports each item
fixed / improved / open and new items, and exits 1 unless the batch passed.
Commit only on a pass. Items where the views disagree, or only one view
disagrees while the other sees the part fine, go to `cameras.md`: re-solve
the camera, do not move geometry. Hotspots (items of one assembly chained
within 7 cm) show where a whole assembly is wrong.

Settings per model in `scripts/edge_audit/config/<model>.json`: ignored
parts (keys, legends), texture parts (interior photo edges ignored),
per-view ignored groups and occluders (fractions of the photo), severity
weights, batch categories and the scene script. Accepted items:
`scripts/edge_audit/config/<model>.suppress.json` or
`work/audit/<model>/suppress.json`, `{"suppress": [{"part": glob, "class": ...,
"view": ..., "near": [view, x, y, px], "key": ..., "reason": ...}]}`.

Limits: only edges are compared, so colour, gloss and texture are not; a
thin trim (such as a 2 mm strip) or a gap in it within a few px of a larger
edge is invisible; small parts the build welded together are named "A or B";
a photo shadow or a mechanism detail the model simplifies reads as
`missing`; a match beyond +-24 px reads as `extra` + `missing` instead of
`offset`. `--since` matches items by place, not by part name: a segment of
each within 8 px in a shared view (model edge, or the photo edge an offset is
measured against), 3D points within 5 cm, a compatible class (offset, angle
and corner; offset with extra or missing) and orientation; names only break
ties, so renamed, split or welded parts keep their items. A model edge a fix moved by up to 2.5 cm
(3D, within the 24 px search radius in the image) keeps its item too. A removed part's
items are fixed only if no new item is at their place. Suppress rules with
`near` match by place and class, whatever the part is now called. Two views of 029 give coarse
cross-checks only: about 10% of the top 20 items were doubtful on review.
More photos with solved cameras (the private `references/private/029/`
set, as `extra_views: [{"id", "photo_path", "camera": {"exact": ...}}]` in the config, rendered at the photo's size) would confirm or reject single-view
items and separate camera from geometry error.

## Current limitations and next measurements

- Both enclosures: verify width, depth, height, bevels, and slopes from dimensioned
  drawings or measured hardware. Current values are model assumptions.
- 1053: refine the hollow hood profile, opening, carrier placement, scale, and
  handle against corresponding photo landmarks. The surrounding 1130 display
  and desk are outside this first assembly.
- 2741: the low shell, loaded paper, keyboard proportions, and carrier placement
  have been corrected. Refine paper curvature, APL glyph details, exact knob axes,
  rear fittings, and authentic keycap dishing next.
- 5471: controls follow IBM's manual rather than illegible generated texture.
  The known hanging underside is intentionally excluded; rear details, exact
  key spacing, paper-guide curvature, and physical dimensions remain provisional.
- TRS-80: first four-unit desktop reconstruction is accepted after six production
  views and five reference comparisons. Keyboard width and monitor width are
  museum constrained; expansion shelf profile, precise key spacing, disk latch,
  monitor rear details, and cable routing remain provisional. See [trs80.md](trs80.md).
- Dual-monitor IBM PC: compact first baseline uses independent chassis, keyboard,
  and CRT assemblies. Monitor angle/offset, wide-key profiles, edge details,
  unseen rear fittings, wear and lettering remain later work; see [pcdual.md](pcdual.md).
- Mechanical motion: carrier travel, element tilt/spin, backspace, and return
  are implemented through separate pivots and checked in the browser. Exact
  character-code mapping, print impact and paper feed remain future work;
  see [animation.md](animation.md).

Build outputs are promoted only after complete renders and GLB bounds/identity
checks. Failed candidates and prior outputs remain under `work/ibm*/` for review.
The preview serves only the latest passing output of each model. Use
`--candidate-only`, matched comparisons, and `accept_candidate.py` for new
refinements so visual review happens before promotion.

029 correction now uses Columbia / IBM manual photos directly. Open card stations, combination keyboard, operator knee clearance, and detached keyboard gap replace the rejected solid-block study. See `029-plan.md` and `/029-comparison/`; upper housing proportions and concealed mechanism details remain provisional.
