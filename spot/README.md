# Spot the differences

A photo of the real equipment beside our latest model, opened at a camera
matched to the photo. Circle what the model lacks or gets wrong, say what is
different, and download: `<timestamp>.png` (the photo with the circle) and
`<timestamp>.txt` (model revision, photo, circle in shown and source pixels,
and the note). Send those back to fix in the next model revision.

- `core/`: shared logic (manifest, Prev/Next order, circle, report), unit tested;
  the later Tauri desktop app reuses it.
- `web/`: the browser app (Rust/Yew, built with trunk). `web/viewer.js` is the
  interactive model view: the GLB in three.js (vendored from `../web/vendor`),
  orbit, pan and zoom, and Reset view to return to the photo's camera.
- `comparisons.json`: the photos per model, in the app's order, and each
  photo's camera. `scripts/spot_render.py` renders the matched views and writes
  `web/data/` (photos, still renders, GLBs, `manifest.json`); it is generated,
  so it is not in git.

```sh
just spot-render            # all; or: just spot-render 029/lcm
just spot-serve             # http://localhost:5805/
just spot-test
```

Camera forms are documented in `scripts/spot_render_blender.py`. To tune a
view, edit its camera, re-render that model and reload; the check image
`work/spot/<model>-<comparison>-check.jpg` shows photo, render and a blend.

The photos are reference evidence, not covered by this repository's license,
and most have no established license: keep the app local unless that changes.
