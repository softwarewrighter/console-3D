# TRS-80: stock key layout from the photo

Note `20261222-120001`: trs80/binarysequence, circle x 548, y 245, r 378: "replace keymap with this one".

Decision (user): copy the photo's stock layout and stock legends; leave off the add-on word-processor labels (SRT, BLK, END, WRD, LNE, PAR, PGE, TNS, DEL, EXC, REP, CON).

The photo's Model I layout differs from ours: BREAK is top right; the row ends are `- =`, `@ ← →`-style arrows, CLEAR and the second SHIFT sit right of ENTER; there is no separate column of arrow keys; the space bar is long and offset left; key positions are staggered as on the photo. Read every key from the photo (the photo is at `spot/web/data/trs80/binarysequence-photo.jpg`; the original is in `work/licensed-originals/`).

- Rewrite the layout (see `scripts/trs80_scene.py` and `textures/trs80-key-legends.png` / its generator) with legends as on the stock keys, cream ENTER keys as in the photo.
- Do this with step `trs80-keypad`.
- Done when: the spot crop for 120001 matches key for key; compare.py passes.
