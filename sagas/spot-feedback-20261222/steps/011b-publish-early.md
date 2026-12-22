# Early publish after the 3279

The user asked (2026-12-22) to publish once the 3279 fixes are in, before the TRS-80 work.

- `just shading-live`; `rm -rf docs/spot && just spot-publish` (the three-pane app with cache busting).
- Commit and push; wait for Pages; confirm the live manifest's glb sha256 for 2741, 1053, 3279, pcdual and macbook match the accepted GLBs.
- Give the user the spot app link in chat (never in the repo).
