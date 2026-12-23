# 048 1130 display box proportions (feedback 20261222-222553)

Note (1130/chm, circle x 705 y 132 r 154, model b46f54047931): "the display is a
rectangular box with depth, the model shows it as flat. Proportions are off.
photo shows short display panel, model shows tall one."

Crop: work/feedback/20261222-222553.png. In the photo the display console is a
long, low box (height well under its depth-plus-face reads as a deep bar), its
light end cap showing real side depth, carried on a post. The model is a tall,
thin slab.

Fix in the vendored external/s1130-3D only: measure face height/width and box
depth from both 1130 photos (chm, chm-2022); make the display a deep, short box;
keep the three-part face (light ends, black lamp field) and re-fit lamp rows to
the shorter face; also apply the earlier finding that the face sits ~0.12-0.15 m
too far forward if the photos agree. Re-deliver, update hand-off and VENDORED.md,
re-render, re-run the crop.
