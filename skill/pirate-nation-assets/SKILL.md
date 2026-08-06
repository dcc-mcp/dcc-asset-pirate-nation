---
name: pirate-nation-assets
description: Search and download CC0 Pirate Nation 2D, 3D, voxel, card, logo, and NFT art as validated AssetDescriptors.
license: MIT
compatibility: "dcc-mcp-core 0.19+, Python 3.7+"
metadata:
  dcc-mcp:
    version: "0.1.0"
    dcc: python
    layer: domain
    tags: [asset, pirate-nation, cc0, game-assets, voxel, 3d-models, download]
    search-hint: "Pirate Nation CC0 game demo assets, pirate voxel models, GLTF, FBX, OBJ, combat cards, logos"
    produces: [asset_descriptor]
    tools: tools.yaml
---

# Pirate Nation Assets

Use this skill to find and download CC0 artwork from Pirate Nation's public art
archive. Search within one collection to keep GitHub API requests bounded.

`download_pirate_nation_asset` returns an `asset_descriptor`. Pass it unchanged
to an engine or DCC import skill. This provider does not modify scenes or projects.
