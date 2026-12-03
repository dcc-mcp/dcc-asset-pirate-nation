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
archive. Search fetches the selected collection's recursive GitHub tree before
filtering it. `limit` caps returned matches, not the fetched tree. In the direct
Python result, `context.truncated` reports GitHub tree truncation only; it does
not report whether the match limit stopped the search. If the number of results
reaches `limit`, increase it (up to 100) or narrow the query. A truncated GitHub
tree can omit results even for a narrower query.

On success, the direct Python result from `download_pirate_nation_asset` stores
the validated descriptor in `context.asset_descriptor`. The current tool
`output_schema` requires a top-level `asset_descriptor` instead; clients or
gateways may wrap the result further. Pass the descriptor unchanged to an engine
or DCC import skill.

The tool writes the asset's basename into `output_dir` and can overwrite an
existing file without prompting, despite its current non-destructive tool
annotation. A failed stream can leave a partial file; an empty result is removed.
Choose an empty output directory. This provider does not modify scenes or projects.
