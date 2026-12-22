# Vendor a working copy of the 5100 model

The 5100 comes from s5100-3D. Never edit that repository; iterate a copy here.

- Copy what builds the delivered GLB (`Ibm5100*.xtl`, `make-ibm5100.xtl`, `scripts/ibm5100_clean_scene.py`, `scripts/build_clean_5100.py`, `scripts/make_5100_legends.py`, `scripts/presentation_colors.py`, needed `textures/` and `models/`, and the justfile recipe) at its current commit into `external/s5100-3D/`, with `VENDORED.md` naming the commit and paths, plus its LICENSE/COPYRIGHT.
- Add a recipe that builds the copy into `work/ibm5100/` and reproduces `spot/external/ibm5100.glb` (sha256, or an explained difference) before any change. Python only through `uv run`.
- Point the 5100 comparisons at the locally built GLB, keeping the copied GLB as the fallback.
- Done when: a local build matches the delivered model and the spot views render from it.
