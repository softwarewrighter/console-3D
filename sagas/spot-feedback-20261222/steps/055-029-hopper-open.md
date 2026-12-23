# 055 029 card hopper: open top, weight bars in front only; whole card path (user, 2026-12-23)

User: "One glaring error is two metal bars on top of the card feeder. In the photos these
are only in front of the card feeder not on top of it. The card feeder needs to be open
so an operator can add decks of blank punch cards. There is no top piece to move out of
the way in the photos." Also: "There are many minor issues with each part of the punch
card path. We may need more reference photos."

Model: scripts/keypunch_scene.py group '029 right card hopper and throat' (card weight
crossbar and arms lying over the hopper well). Fix from the photos: open hopper, bars only
at the front; then audit the whole card path (hopper, feed, punch station, read station,
stacker, card holder) with the edge audit (scripts/edge_audit/) and fix its backlog.
