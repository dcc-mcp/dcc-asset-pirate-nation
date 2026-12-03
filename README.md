# Pirate Nation Assets for DCC-MCP

Search and download [Pirate Nation Art](https://github.com/proofofplay/piratenation-art)
assets for game demos. Upstream artwork is CC0-1.0; this repository contains only
the provider Skill and does not mirror artwork.

The Skill returns validated `AssetDescriptor` objects. Engine and DCC import remain
the consuming adapter's responsibility.

The download tool writes the asset's basename into `output_dir` and can overwrite
an existing file without prompting, despite its current non-destructive tool
annotation. Choose an empty output directory and check asset rights before use.

![Search, download, and validate Pirate Nation game assets](docs/images/pirate-nation-assets-showcase.webp)
