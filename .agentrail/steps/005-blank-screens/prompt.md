# Blank screens on every model

Note `20261222-114220`: 3279/finnegan, circle x 615, y 297, r 211: "make image on the screen look more like this".

Decision (user): models have blank screens; later interactive use adds text and graphics.

- Remove the baked screen images: 3279 (`3279-area-chart.png`, `scripts/equipment_scene.py`), pcdual left and right monitors (`pcdual-apl-screen.png`, `pcdual-apple-screen.png`, `scripts/pcdual_scene.py`), MacBook (`macbook-apl-screen.png`). The TRS-80 is already off.
- Each screen becomes a dark, slightly glossy, non-emissive glass with its mesh, name and UVs kept, so a viewer can texture it at run time. Keep the curved CRT shapes.
- Remove the now unused textures and their generators if nothing else uses them.
- The 5100 screen comes from s5100-3D: fixed in the vendored copy (step `5100-blank-screen`).
- sw-apl may texture these screens by material or node name: list the names in the hand-off step.
- Done when: every affected model builds, passes compare.py, and its spot views show a blank screen.
