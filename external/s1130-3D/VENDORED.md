# Vendored copy of s1130-3D

Source: softwarewrighter/s1130-3D at commit
f6301d7b214ec35af8c54cde9642493533a9dd8c ("Set each data switch state
explicitly"). That repository owns the IBM 1130 model; console-3D keeps
this copy only to fix spot-the-differences notes and offer the changes back.

Copied paths (from the commit, `git show f6301d7:<path>`):

- COPYRIGHT
- LICENSE
- README.md (changed: two-part desk top, plain door, display face, 446 parts)
- justfile (the source repository's recipes, for reference; not used here)
- make-ibm1130.xtl (changed: viewer card text)
- Ibm1130.xtl
- Ibm1130Colors.xtl (changed, see below)
- Ibm1130Desk.xtl (changed, see below)
- Ibm1130DiskDrive.xtl (changed, see below)
- Ibm1130DisplayPanel.xtl (changed, see below)
- Ibm1130Keyboard.xtl (changed, see below)
- Ibm1130Printer.xtl (changed, see below)
- scripts/make-open-glb.js

Not copied: 1130-diagrams/ and images/ (reference scans and README pictures,
not needed to build), .gitignore.

## Build

From the console-3D root: `just build-1130`. It runs the source's
`just render` equivalent with console-3D's X_eTaL-extensions (release
xetal-x, blender extension), Blender 5.1 from /Applications/Blender.app
(override with BLENDER_1130), and a uv venv for the launcher's Python,
with work/ibm1130-local/ as the working directory. Output:
work/ibm1130-local/work/ibm1130/out/ (ibm1130.glb, ibm1130-open.glb,
.blend, .obj, PNG renders, report.txt). The Blender step holds a slot from
scripts/gpu_slot.py.

Reproduction of f6301d7 before any change: the generated scene.py and
report.txt were byte-identical to s1130-3D's own build, and the GLB had the
same size and identical JSON chunk; the only binary difference was the
triangle order inside the "printer typeball" index buffer (the same 168
triangles, differently ordered/rotated, from Blender's triangulation), so
the sha256 differed (dfd97bf64d8f... vs delivered fd712aa35a47...) while the
geometry matched.

## Local changes

Rounds are listed together; where the two-part desk top (the latest round) differs from an earlier item (the flat, level well; the 0.620 x 0.320 m panel; the hatch hinge at z 0.7225), the desk-top item and the diff below are what the files now hold.

See the hand-off, sagas/spot-feedback-20261222/handoff/s1130-3D.md, for the
full diff.

- Ibm1130Keyboard.xtl: the keyboard well is flat (no 11 degree tilt) and
  level with the desk top; the dark panel ("console bezel plate") is
  0.620 x 0.320 m, inset flush (0.5 mm proud) in a light desk-top fill
  ("console trim border", now desk cream, 0.720 x 0.360 x 0.035 m) that
  closes the well; the panel sits right of center (well at x -0.285), with a
  wider light margin on its left. Spot note 20261222-112718 ("make panel
  flat to the table"), steps 032-1130-more and 038-1130-remaining.
- Ibm1130Desk.xtl: "desk top right hinge" lowered to z 0.7225 so the right
  desk top is level with the left (was 1.75 cm higher); the well opening is
  deeper ("desk top left rear" and "desk top left side" end at y -0.005);
  "desk trim front left" runs the whole left section's front edge.
- Ibm1130Printer.xtl: the console printer is 6 cm further back, behind the
  deeper panel.
- Ibm1130DiskDrive.xtl: "disk front opening" and "disk front door hinge"
  4.5 cm lower, so the door stays under the lowered desk top.
- Ibm1130DisplayPanel.xtl: the display posts stand on the desk top beside
  the printer (x +-0.295 from the panel center, z 0.74 to 1.05) instead of
  running through it.
- Ibm1130Desk.xtl (door): the louver grille and latch handle are removed;
  an IBM badge (four "door badge ..." parts) sits near the door's upper
  right, as in the CHM photo.
- Ibm1130Keyboard.xtl (keys) and Ibm1130Colors.xtl: key layout and colors
  from the CHM photos: a 2 x 4 left block of gray, teal, maroon and olive
  keys; light gray typewriter keys with blue function keys and space bar,
  7.5 cm further forward; a 2 x 4 right cluster of white, green,
  red-orange, red and blue switches; five new colors.
- Ibm1130DisplayPanel.xtl (sign): the IBM 1130 sign is a white plate with a
  black IBM block and dark 1130 lettering, standing on the top left of the
  display.
- Desk top in two parts (spot notes 20261222-194013, -194116): a flat gray
  rear shelf, full width, under the printer and display posts (top 0.775),
  and a white full-width front panel sloping down 11 degrees toward the
  operator, the dark keyboard panel (0.535 x 0.224 m, triangulated from
  both photos) flush in its cutout ("keyboard well" group tilted 11
  degrees, keys re-placed); the hinged right hatch is the right part of the
  white panel, hinged at its back edge; tilted fills close the wedge gaps
  under the slope; the printer stands on the shelf. Ibm1130Desk.xtl,
  Ibm1130Keyboard.xtl, Ibm1130Colors.xtl (shelfGray), Ibm1130Printer.xtl.
- Ibm1130DisplayPanel.xtl (display face, spot note 20261222-220356): black
  only over the lamp field (0.516 m), light end panels (0.102 m each) behind
  the EPO knob and the mode switch, the lamp field's x positions 0.9 of the
  source's; the sign's letters and digits as separate blocks so it reads as
  lettering.
- Ibm1130DisplayPanel.xtl (display box, spot note 20261222-222553): a
  long, low, deep box, 0.720 x 0.145 m face and 0.150 m deep (was 0.210
  high, 0.110 deep), lamp rows re-fitted to the lower face, sign lowered,
  the whole display 8 cm further back with its posts.
- README.md, make-ibm1130.xtl: describe the flush panel and the plain door
  with its badge; 446 parts, 12,036 triangles.
