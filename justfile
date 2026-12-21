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
    cd spot/web && trunk build --release --public-url /console-3D/spot/ --dist ../../docs/spot
