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

   **Where to print on it (step 057, "prints on the holes in the margin").**
   The sheet is now a real continuous form with pin-feed strips, placed so
   column 1 lies just right of the left strip. Don't start text at the
   sheet's left edge: **start text at `column1_u`; the pin strips are
   `u < u0` and `u > u1`** (`print_area_uv = [u0, v0, u1, v1]`).

   - Size: 14 7/8 in (377.8 mm) wide, the widest standard form that fits.
     The 2741 takes forms up to 15 1/2 in with a 13 in writing line
     (A27-3002-0 p6, GA24-3415 p9). But a 15 1/2 in form with its left strip
     just left of column 1 would end at x +0.212 m, past the platen end
     (+0.200) and the carriage opening (+0.196). Pin strips are 1/2 in each
     side; 13 7/8 in lies between them, enough for the 13 in line.
   - Position (Blender metres, X right, Y back, Z up; glTF X, Z, -Y): x from
     -0.1820 to +0.1958. The left strip ends at x -0.1693, 2.9 mm left of
     column 1's character cell. Column 1 is the position scale's 0, struck by
     the type element with the carrier at `mechanism.json` `left_x_m` =
     -0.1651. Column 131 (scale 130) is at +0.1651, inside the right strip
     (from +0.1831). The sheet wraps the platen front from 50 deg below the
     strike line and rises back over the rear cover. Its lower edge is under
     the platen at z 0.164, its top edge at z 0.270 (bounds in glTF:
     x -0.182..0.196, y 0.164..0.270, z -0.153..-0.060).
   - UVs (TEXCOORD_0): u runs across the sheet left to right, v up the sheet
     in the feed direction (v = 0 at the lower edge under the platen, v = 1
     at the top edge). A Three.js `CanvasTexture` with its default
     `flipY = true` therefore draws an upright page: canvas top row = top of
     the sheet. (TEXCOORD_1 is the baked-occlusion set; ignore it.)
   - Node extras, read as `object.userData` after GLTFLoader:

     | Key | Value | Meaning |
     |---|---|---|
     | `print_area_uv` | `[0.03361, 0.0, 0.96639, 1.0]` | `[u0, v0, u1, v1]`: the paper between the pin strips |
     | `pin_strip_in` | `0.5` | width of each pin-feed strip |
     | `form_width_in` | `14.875` | form width |
     | `pitch_cpi` | `10` | characters per inch |
     | `line_pitch_lpi` | `6` | lines per inch |
     | `column1_u` | `0.04465` | centre of column 1 (scale 0, carrier at `left_x_m`) |
     | `column_step_u` | `0.006723` | u per column (2.54 mm) |
     | `columns` | `131` | scale 0..130 |
     | `print_line_v` | `0.12029` | v of the current print line (the strike line on the platen front) |
     | `line_step_v` | `0.028092` | v per line (1/6 in); earlier lines sit at `print_line_v + k * line_step_v` |
     | `sheet_length_m` | `0.1507` | length of the sheet along v |
     | `uv_note` | text | the same rules in one sentence |
     | `hidden` | `true` | unchanged: hide on load, show when printing |

   - Placing character c (1-based) on line k back from the current one:
     `u = column1_u + (c - 1) * column_step_u`,
     `v = print_line_v + k * line_step_v`. A glyph cell is `column_step_u`
     wide and `line_step_v` tall.
   - Checked with a test render: a texture with pin holes in the strips and a
     column-1 marker puts the marker under the type element with the carrier
     at column 1 (`work/ibm2741/sheet-test-20261223/`, not committed).

3. **Shapes changed** (names of interactive parts were kept wherever the
   part survived): the 2741 is at true scale since step 056 (body 0.500 m
   wide, 0.375 m deep, cover top 0.1905 m; it was 0.640 m wide and 0.11 m
   high), with the platen axis at x-span 0.40 m, y 0.078, z 0.178 (Blender); the 1053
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

## IBM 029: the punched card node (2026-12-23; moved 2026-12-28)

The IBM 029 GLB (`spot/web/data/029/ibm029.glb`, sha256 `94c99856c498...`; the card node is as in `bd673f759a23`) has
changed. The model is now at IBM/CHM size (0.91 m wide desk; it was 1.30 m).

**2026-12-28 (029 batch 01):** the whole card path between the end cheeks moved
22 mm left (measured against the photos), the card and punch station with it.
Only x values changed: `punch_x_m` 0.11838 -> 0.09638 and the node's origin x
by the same amount. Node name, extras' meaning and UVs are unchanged.

- The node **`static 029 punched card print`** is the card in the transport, at
  the punch station. It is one card and nothing else: a 0.18 mm thick box, 24
  vertices, with the material `029 punched card print` (texture
  `textures/029-card.png`). Translating the node moves the whole card.
- **The card holder above the keyboard pod has been removed**, together with its
  card (the user said it is not standard: it appears in one photo only). It
  was not given another material. It is gone, and the pod's top is flat.

### Node, pivot and bounds

- **Pivot.** The node's origin is the centre line of column 1 on the card's
  9-edge (bottom), on the printed face.
  - glTF translation: (0.09638, 0.80203, -0.04091).
  - Blender (Z up, front -Y): (0.09638, 0.04091, 0.80203).
  - The node has no rotation or scale, and its parent is the identity.
- **Bounds at rest** (column 1 under the punch), Blender coordinates:
  x 0.090 .. 0.277, y 0.0409 .. 0.0907, z 0.802 .. 0.868. That is 187 mm wide
  and 82.6 mm up the inclined card bed, 37 degrees from vertical. In glTF,
  (x, y, z) is (x, z, -y).

### UVs (printed face, toward the operator)

- **u** runs from 0 at the card's left edge (the column 1 end, at the punch) to
  1 at the right edge (the column 80 end).
- **v**, in Blender's convention, runs from 0 at the 9-edge to 1 at the 12-edge.
  - Stored in glTF TEXCOORD_0 (top-left origin), the 12-edge is v = 0.
  - So the image's top row (where the texture prints IBM 29 CARD PUNCH) lies
    along the 12-edge with glTF's default flipY = false.
- The card's thin edges and back sample a blank margin of the texture, at uv
  (0.995, 0.012).

### Motion extras (glTF `extras` on the node)

| key | value |
|---|---|
| `punch_x_m` | 0.09638: glTF x of the punch line, where the current column is punched and printed |
| `column_pitch_m` | 0.0022098 (0.087 in) |
| `columns` | 80 |
| `motion_axis` | [-1, 0, 0] in glTF: to the left, along the bed |
| `start_offset_m` | 0, when column 1 is under the punch |
| `column1_u` | 0.034034: column 1's centre is 0.251 in from the left edge of a 7.375 in card |
| `column_step_u` | 0.011797 (0.087 / 7.375) |
| `note` | "for column n (1-based), translate the node by (n-1)*column_pitch_m along motion_axis; ..." |

The card moves; the punch stays still. Cards travel right to left: hopper,
punch station, read station, stacker (FETOM S225-3358-4 Fig 1-2, GA24-3332-6
p11). So at column n:

- the column being punched is at u = column1_u + (n-1)*column_step_u, on the
  punch line x = punch_x_m;
- the holes and print already done (columns < n) lie to its left (smaller u),
  and appear left of the punch;
- the columns not yet punched lie to its right, toward the feed.

### Worked example (glTF node translation x; y and z do not change)

| column n | offset along motion_axis | node x | card spans (glTF x) | column n's u |
|---|---|---|---|---|
| 1 | 0 | 0.09638 | 0.0900 .. 0.2770 | 0.034034 |
| 2 | 0.0022098 | 0.09417 | 0.0878 .. 0.2748 | 0.045831 |
| 80 | 0.1745742 | -0.07819 | -0.0846 .. 0.1024 | 0.966 (= 0.034034 + 79 x 0.011797) |

The whole travel stays inside the card bed opening, which runs from
x -0.331 to 0.313. The punch station block (x 0.069 .. 0.118) stands in front
of the card near the punch line, as on the machine. The read station casting
(x -0.135 .. -0.092) is just beyond the card's left edge at column 80, about
one card length from the punch.
