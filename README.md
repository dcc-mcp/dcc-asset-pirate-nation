# Pirate Nation Assets for DCC-MCP

Search and download [Pirate Nation Art](https://github.com/proofofplay/piratenation-art)
assets for game demos. Upstream artwork is CC0-1.0; this repository contains only
the provider Skill and does not mirror artwork.

## Agent workflow

AI agents should use `dccmcp` for discovery and tool calls. The `dcc-mcp-cli`
executable remains a compatibility alias. Prefer typed skills and tools over
running the Python scripts directly.

### Install or update the CLI

`dccmcp` is the preferred control path for shell-capable agents. Install the
latest official release when it is missing:

```bash
# Linux/macOS
curl -fsSL https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-core/main/scripts/install-cli.sh | sh

# Windows PowerShell
powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-core/main/scripts/install-cli.ps1 | iex"
```

Keep the CLI current through the release manifest:

```bash
dccmcp update check
dccmcp update
```

Install this provider through the official CLI marketplace:

```bash
dccmcp marketplace add dcc-mcp/dcc-asset-pirate-nation
dccmcp marketplace install pirate-nation-assets
```

Then discover and call the installed tools:

```bash
dccmcp dcc-types
dccmcp list
dccmcp search --query "pirate nation assets" --dcc-type python
# Follow the returned next_step before calling the selected tool.
dccmcp call <tool-slug> --json '{"key":"value"}'
```

`dcc-types` reports release-catalog support and `list` reports live sessions.
If a search returns a `next_step`, follow it to load the skill, describe the
tool, or call it as directed. The provider tools are
`search_pirate_nation_assets` and `download_pirate_nation_asset`.

### Python dependency

No dependency manifest is needed for this asset-only repository. Direct Python
execution requires `dcc-mcp-core>=0.22.2` and `Python>=3.7`:

```bash
python -m pip install "dcc-mcp-core>=0.22.2"
```

The CLI-managed runtime provides this dependency.

The download entrypoint constructs and validates an `AssetDescriptor`. Its direct
Python success result stores the descriptor under `context.asset_descriptor`;
the current tool `output_schema` instead requires it at the top level. A client
or gateway may wrap the result further. Engine and DCC import remain the
consuming adapter's responsibility.

The download tool writes the asset's basename into `output_dir` and can overwrite
an existing file without prompting, despite its current non-destructive tool
annotation. A failed stream can leave a partial file; an empty result is removed.
Choose an empty output directory and check asset rights before use.

## Development checks

Run the offline smoke test with a Python 3.7+ interpreter and the minimum
supported core release:

```bash
python -m pip install "dcc-mcp-core>=0.22.2" pyyaml
python tests/smoke_test.py
```

Continuous integration runs the same check on Python 3.7 and 3.11 and verifies
the repository documentation with the `scripts/docs_lint.py` contract checker.

![Search, download, and validate Pirate Nation game assets](docs/images/pirate-nation-assets-showcase.webp)
