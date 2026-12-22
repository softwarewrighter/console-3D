# Keep the models the tester saw; show photo, recent model and latest model side by side

The user wants every fix judged as: original photo | recent model (what the tester circled) | latest model. Do this before any fix.

- Baseline: copy each GLB the tester saw (the sha256 in each note under `spot/feedback/20261222/`) into `spot/baseline/20261222/<model>.glb` with a `.json` (model, sha256, source path, date). The accepted GLBs now in `work/<stem>/out/` (and `spot/external/` for 1130 and 5100) are those versions; check each sha256 prefix against the notes: 2741 bc86ee8e2951, 1053 618db2167b06, 1130 fd712aa35a47, 5100 949be8644c75, 3279 32704ce80438, trs80 ea03ae2040b3, pcdual f429b6097cf7. Also snapshot cor24, 029, macbook so every model has a "before".
- `scripts/spot_render.py`: render the baseline beside the current model with the same camera (`<photo>-before.jpg`), add `before_glb` / `before_sha256` to the manifest. `--public` publishes them too.
- Spot app (`spot/web`): three panes, photo | recent model | latest model, each labelled with its sha256; the circle drawn on the photo is mirrored on both model panes; the latest pane stays the interactive three.js view, the recent pane may be the still render. The text download names both sha256s. Keep Lucy's viewer controls; no second keyboard listener. Update `spot-core` tests.
- `scripts/spot_feedback_crop.py`: write three tiles (photo, before, latest) around the circle.
- `accept_candidate.py` already keeps older accepted builds as `work/<stem>/out-before-accepted-*` (local only); the committed baseline is what the app compares against. A later feedback round starts a new baseline folder.
- Done when: locally the app shows three panes for every comparison, and before = latest for all models (nothing fixed yet).
