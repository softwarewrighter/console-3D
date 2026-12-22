# 2741: hide the paper

Note `20261222-111419` (same note also saved as 111418): 2741/front, circle x 708, y 260, r 495: "remove paper".

The photo shows no paper: the platen, paper bail and its rollers are bare. The model has a tall cream sheet standing above the platen.

- Keep the paper as its own named node (sw-apl may draw typed output on it) but hide it in the exported GLB (glTF has no hidden flag: export it under a parent named `2741 paper (hidden)` and mark it with an extras flag `hidden: true`, or check how the live viewer and the spot viewer treat it; both must show no paper).
- Make sure nothing else depends on the paper being visible (bail rollers should sit on the platen).
- Done when: the spot crop for 111419 shows the bare platen; the 2741 still passes compare.py.
