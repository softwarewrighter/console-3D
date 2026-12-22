# Spot the differences

A photo of the real equipment beside our latest model, opened at a camera
matched to the photo. Circle what the model lacks or gets wrong, say what is
different, and download one small text file, `<timestamp>.txt`: the model
revision, the photo's ID (`model/comparison`) and hash, the circle's center and
radius in shown and source pixels, and the note. That is enough to redraw the
circle on the same photo, so no image is sent. Send the files back to fix in
the next model revision.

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
just spot-serve             # serve the app locally
just spot-test
```

Camera forms are documented in `scripts/spot_render_blender.py`. To tune a
view, edit its camera, re-render that model and reload; the check image
`work/spot/<model>-<comparison>-check.jpg` shows photo, render and a blend.

## Photos and licenses

Every photo comes from the licensed catalog `references/licensed/photos.json`,
built by `scripts/licensed_photos.py`: Wikimedia Commons photos whose author,
license and SHA-1 were read from each file page (the photo index PDF beside it
was only the finding aid), and the repository owner's COR24-TB photo under this
repository's MIT license. A comparison names its photo by catalog slug; the app
shows each photo's title, author, license and file page links, and our changes
(resizing, cropping), as CC BY and CC BY-SA require, and the downloaded text
repeats them. Licensed derivatives in `references/licensed/` stay under their
source photo's license (see `references/licensed/README.md`), not this
repository's. A comparison may still name a `photo` and free-text `credit`
for local review; `spot_render.py --public` leaves those out of a published
build.

## Recent and latest

`spot/comparisons.json` names a `baseline` folder (now `spot/baseline/20261222/`)
holding each model as it was when the last round of feedback was written. The app
shows three panes: the photo, that recent model (a still from the same camera)
and the latest model (interactive), with the circle drawn on all three. The
downloaded text names both revisions. `scripts/spot_feedback_crop.py` makes the
same three-way crop around a saved note's circle for review. A new round of
feedback starts a new baseline folder.
