# 1053: rectangular button

Note `20261222-112407`: 1053/chm-2022, circle x 255, y 295, r 33: "make button rectangle".

The photo shows a small blue rectangular push button on the black front panel at the left end, left of the tab-stop scale. The model has no button there (the circle falls on the first round tab lever).

- Add a blue rectangular button with a small square cap on the front panel's left end (`build_1053` in `scripts/console_scene.py`). Check the spot camera for 1053/chm-2022 too: if the circle lands on a different part because the view is off, refit it first.
- Generalize: check the other 1053 view (chm) and any other round control that should be rectangular.
- Done when: the spot crop for 112407 shows the button where the photo has it; compare.py passes.
