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
