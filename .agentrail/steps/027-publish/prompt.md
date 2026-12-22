# Publish

- `just shading-live`; `rm -rf docs/spot && just spot-publish`.
- Commit (feedback files, saga, models, textures, docs/live, docs/spot) and push.
- Wait for Pages; confirm the live spot manifest's glb sha256 for every changed model matches the accepted GLB.
- Give the user the spot app link (in chat only, never in the repo).
