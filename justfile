set positional-arguments

default:
    @just --list

setup:
    bash scripts/setup.sh

render:
    python3 scripts/build.py all

render-1053:
    python3 scripts/build.py 1053

render-2741:
    python3 scripts/build.py 2741

render-5471:
    python3 scripts/build.py 5471

render-pcdual:
    python3 scripts/build.py pcdual

render-trs80:
    python3 scripts/build.py trs80

render-gpu:
    python3 scripts/build.py all --device OPTIX

viewer:
    python3 scripts/make_preview.py

compare:
    python3 scripts/compare.py

view-compare:
    bash scripts/open_viewer.sh http://127.0.0.1:5803/compare.html

serve:
    python3 -m http.server 5803 --bind 0.0.0.0 --directory work/preview

view:
    bash scripts/open_viewer.sh

view-animate:
    bash scripts/open_viewer.sh http://127.0.0.1:5803/animate.html?model=2741

shading-preview *args:
    uv run scripts/make_shading_preview.py {{args}}

shading-serve: shading-preview
    uv run python -m http.server 5804 --bind 0.0.0.0 --directory work/shading-preview

# Review unaccepted candidates in the same page.
shading-review:
    uv run scripts/make_shading_preview.py --candidates
    uv run python -m http.server 5804 --bind 0.0.0.0 --directory work/shading-preview

# Refresh the GitHub Pages copy (docs/live) from the accepted outputs.
shading-live:
    uv run scripts/make_shading_preview.py --out docs/live

view-serve: viewer
    python3 -m http.server 5803 --bind 0.0.0.0 --directory work/preview

# Spot the differences (spot/): render the photo-matched model views, then
# serve the browser app. ONLY: a model id or model/comparison.
spot-render *only:
    uv run scripts/spot_render.py {{only}}

# Bob (Metal path tracer) renders of the spot views, below each comparison in the
# app (spot-render runs this too; cached). ONLY: a model id or model/comparison.
spot-bob *only:
    uv run scripts/spot_bob.py {{only}}

spot-test:
    cd spot && cargo test -p spot-core

spot-serve:
    cd spot/web && trunk serve --address 0.0.0.0 --port 5805

spot-build:
    cd spot/web && trunk build --release

# Build the published app into docs/spot (GitHub Pages, under /console-3D/spot/):
# licensed photos only, then the release build for that path.
spot-publish:
    uv run scripts/spot_render.py --public none
    uv run scripts/spot_bob.py --all
    cd spot/web && trunk build --release --public-url /console-3D/spot/ --dist ../../docs/spot

# Build the vendored IBM 1130 model (external/s1130-3D, see its VENDORED.md)
# into work/ibm1130-local/work/ibm1130/out/ with Blender 5.1 (BLENDER_1130 overrides).
build-1130:
    #!/usr/bin/env bash
    set -euo pipefail
    root="$PWD"; local="$root/work/ibm1130-local"; ext="$root/X_eTaL-extensions"
    mkdir -p "$local"
    [ -x "$local/.venv/bin/python" ] || uv venv -q "$local/.venv"
    cd "$local"
    XETAL_PYTHON="$local/.venv/bin/python" \
    BLENDER="${BLENDER_1130:-/Applications/Blender.app/Contents/MacOS/Blender}" \
    XETAL_PATH="$ext/extensions/blender/lib:$root/external/s1130-3D" \
    XETAL_EXT_LIB_PATH="$ext/target/release" \
      uv run --no-project python -I "$root/scripts/gpu_slot.py" \
      "$ext/target/release/xetal-x" --ext "$ext/extensions/blender" run "$root/external/s1130-3D/make-ibm1130.xtl"
    node "$root/external/s1130-3D/scripts/make-open-glb.js" work/ibm1130/out/ibm1130.glb work/ibm1130/out/ibm1130-open.glb
    shasum -a 256 work/ibm1130/out/ibm1130.glb work/ibm1130/out/ibm1130-open.glb

# IBM 5100 from the vendored s5100-3D copy (external/s5100-3D, see VENDORED.md):
# builds work/ibm5100-local/candidate-<time>/ibm5100-clean.glb; deliver by hand
# to spot/external/ibm5100.glb with its provenance in spot/external/ibm5100.json.
build-5100:
    uv run --no-project python -I scripts/gpu_slot.py uv run --no-project python -I external/s5100-3D/console3d_build.py

# README Bob renders (images/bob/): one textured Bob shot per model, from the parts
# scripts/spot_bob.py exported for VIEW, with Bob's automatic framing (CAMERA overrides).
readme-bob model view camera="":
    #!/usr/bin/env bash
    set -euo pipefail
    out=work/readme-bob; mkdir -p "$out" images/bob
    sed -E 's/ \| move\([^)]*\) \| rot\([^)]*\)//' "work/spot-bob/{{model}}/{{view}}.pipe" | grep -v '^camera\|^render\|^light\|^sun\|^world' > "$out/{{model}}.pipe"
    [ -n "{{camera}}" ] && echo "camera({{camera}})" >> "$out/{{model}}.pipe"
    echo 'render(size=(1000,800), spp=128)' >> "$out/{{model}}.pipe"
    bob eval -q --render "$out/{{model}}-bob.png" "$out/{{model}}.pipe"
    uv run --no-project --with pillow python -I -c "from PIL import Image; Image.open('$out/{{model}}-bob.png').convert('RGB').save('images/bob/{{model}}-bob.jpg', quality=90)"
