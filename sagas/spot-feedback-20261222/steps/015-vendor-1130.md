# Vendor a working copy of the 1130 model

The 1130 comes from s1130-3D. Never edit that repository; iterate a copy here.

- Copy its model sources (the `Ibm1130*.xtl` files, `make-ibm1130.xtl`, `scripts/make-open-glb.js`, and what its justfile's build recipe needs) at its current commit into `external/s1130-3D/`, with a `VENDORED.md` naming the source commit and the copied paths. Its LICENSE/COPYRIGHT come along.
- Add a recipe that builds the vendored copy into `work/ibm1130/` and reproduces the current GLB (same sha256 as `spot/external/ibm1130.glb`, or an explained difference) before any change.
- Point the 1130 and 1053 comparisons at the locally built GLB (`model_glb` in `scripts/spot_render.py`), keeping the copied GLB as the fallback.
- Done when: a local build matches the delivered model and the spot views render from it.
