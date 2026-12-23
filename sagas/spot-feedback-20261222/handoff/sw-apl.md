# Hand-off for the sw-apl repository owner

console-3D does not edit sw-apl. This note says what changed in the models
sw-apl uses after the 2026-12-22 spot-the-differences feedback, so the sw-apl
owner can copy the new GLBs in and adjust their code. The sha256 values are
refreshed at the end of the saga; `docs/live/models.json` and
`spot/web/data/manifest.json` list the published ones.

## Behaviour changes to handle

1. **Every screen is blank.** Models no longer carry screen artwork (the 3279
   area chart, the MacBook APL wallpaper, the dual PC's green text and graphics
   are gone; the `textures/3279-area-chart.png` and `macbook-apl-screen.png`
   files were deleted). Each screen is dark, non-emissive glass with its UVs
   kept, so sw-apl can put its own canvas or texture on it at run time. Mesh
   names to target:

   | Model | Screen node |
   |---|---|
   | 3279 | `static 3279 graphics screen` (material `3279 graphics screen`) |
   | MacBook | `MacBook open display` (material `MacBook APL wallpaper`, name kept) |
   | Dual PC | `static left APL monitor green phosphor`, `static right graphics monitor green phosphor` |
   | TRS-80 | `static unpowered gray CRT phosphor` |
   | 5100 | `5100 display screen assembly` |

2. **The 2741's paper is hidden by default.** The node `2741 loaded paper
   sheet` is still in the GLB, with glTF `extras: {"hidden": true}`. Three.js's
   GLTFLoader puts that in `object.userData.hidden`; to keep it hidden, set
   `object.visible = false` for such nodes after loading, and show it when
   sw-apl prints to the 2741. console-3D's viewers do exactly this.

3. **Shapes changed** (names of interactive parts were kept wherever the
   part survived): the 2741 is wider (0.640 m) with a new front face; the 1053
   has labelled TAB/SPACE/RETURN keys (now left to right in that order) and a
   new tab set/clear button; the 3279 front is 0.528 x 0.370 m with a new
   stand and keyboard case; the TRS-80 is the later Model I with the numeric
   keypad, stock key layout and two Mini Disk drives. Re-check any camera
   positions or hit areas sw-apl hard-codes for these.

## Files to copy

The accepted GLBs are in `work/<model>/out/` (not committed) and published
under `docs/live/<model>/` and `docs/spot/data/<model>/`. The 1130 and 5100
are built from the vendored copies in `external/` (see their `VENDORED.md`);
their upstream owners have their own hand-offs beside this file.

## IBM 029: the punched card node (2026-12-23)

The IBM 029 GLB (`spot/web/data/029/ibm029.glb`, sha256 `6863b567d4e7...`) has
changed. The model is now at IBM/CHM size (0.91 m wide desk; it was 1.30 m).

- The node **`static 029 punched card print`** is now one card: the card being
  punched, lying in the card bed at the punch station. It is a single quad
  (4 vertices, 2 triangles) with the material `029 punched card print`
  (texture `textures/029-card.png`). No other part uses that material.
- **The card holder above the keyboard pod has been removed**, together with its
  card (the user said it is not standard: it appears in one photo only). It
  was not given another material. It is gone, and the pod's top is flat.

### Card bounds (Blender coordinates: metres, Z up, front -Y, right +X)

    x 0.112 .. 0.299   (187 mm, one real card)
    y 0.0409 .. 0.0907
    z 0.802 .. 0.868   (82.6 mm along the inclined bed, 37 degrees from vertical)

In glTF (Y up), (x, y, z) maps to (x, z, -y).

The card lies on the inclined card bed (normal (0, -0.88, 0.47) before the
model's height scale, so it faces the operator and upward), 0.24 mm in front
of the bed. A 0.18 mm cream card-stock body behind it is part of the node
`static 029 cream card stock.001`.

### UV orientation

| corner (Blender xyz) | uv | card |
|---|---|---|
| (0.112, 0.0409, 0.802) | (0, 0) | column 1, 9-edge (bottom) |
| (0.299, 0.0409, 0.802) | (1, 0) | column 80, 9-edge |
| (0.299, 0.0907, 0.868) | (1, 1) | column 80, 12-edge (top) |
| (0.112, 0.0907, 0.868) | (0, 1) | column 1, 12-edge |

- **u** runs from column 1 (u = 0, left, at the punch line) to column 80 (u = 1, right).
- **v** runs from the 9-edge (v = 0) up the bed to the 12-edge (v = 1).
- The texture's image top is the 12-edge, and it is printed IBM 29 CARD PUNCH there.

Cards travel right to left, so column 1 is registered at the punch station, at
x = 0.112. The columns still to be punched lie to its right, toward the feed.
Source: FETOM S225-3358-4 Fig 1-2, GA24-3332-6 p11.
