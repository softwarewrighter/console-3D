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

## Reference findings (2026-12-23, search agent; files in references/private/029/)

- The two grey blocks at the hopper's front edge are the feed-knife covers (parts catalog
  S124-0085-5, "COVER-FEED KNIFE ASSEMBLY"); the card weight belongs to the stacker (upper
  left), per FETOM S225-3358-4 p5-6 and GA24-3332-6 p11.
- Hopper: open-topped box; deck stands on its 9-edge, face forward, pushed forward by a spring
  card pusher; feed knives 0.015-0.040 in above the front card (FE Maint 225-3357-3 p33 Fig
  4-3; FETOM p21 Fig 2-13). About 500 cards (about 3.25 in of deck plus pusher travel).
- Overall size (five CHM catalog units): 35.75-36 in W x 38-40 in H x 29.5 in D.
- Read station about one card length (7.4+ in) left of the punch station (GA24-3332-6 p11).
- Stacker on the upper left, level with the hopper; cards at an angle, 12-edge to the rear,
  held by the card weight; scale on the bed (parts p112, p115).
- Exploded views: parts catalog Fig 1 (p23-24), Fig 13 card transport (p63-69), Fig 15 hopper
  and feed (p101-102), Fig 17-18 stacker (p112, p115).
- Openly licensed photos worth adding to references/licensed: commons-vcvsw-moore-029 (CC BY
  2.0), commons-csic-perforadora-029 (CC BY-SA 2.0), commons-lcm-mabel (CC BY-SA 3.0).
