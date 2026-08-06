import urllib.request
from pathlib import Path

from dcc_mcp_core.asset_import import AssetAttribution, AssetDescriptor, AssetFileVariant
from dcc_mcp_core.skill import skill_entry, skill_exception, skill_success

from _pirate_nation import LICENSE, REVISION, media_url, source_url, validate_path


def asset_descriptor(asset_path, local_path):
    descriptor = AssetDescriptor(
        asset_id="pirate-nation:{}:{}".format(REVISION, asset_path),
        variants=[AssetFileVariant(local_path=str(local_path), format=Path(local_path).suffix.lstrip(".").lower() or "unknown", preferred=True)],
        attribution=AssetAttribution(source_url=source_url(asset_path), license_spdx=LICENSE, author="Proof of Play", attribution_text="Pirate Nation Art by Proof of Play — CC0 1.0."),
        extra={"revision": REVISION, "repository_path": asset_path},
    )
    descriptor.validate()
    return descriptor.to_dict()


@skill_entry
def main(asset_path, output_dir, **_):
    try:
        asset_path = validate_path(asset_path)
        target_dir = Path(output_dir).expanduser().resolve()
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / Path(asset_path).name
        request = urllib.request.Request(media_url(asset_path), headers={"User-Agent": "dcc-mcp-pirate-nation/0.1"})
        with urllib.request.urlopen(request, timeout=300) as response, target.open("wb") as stream:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                stream.write(chunk)
        if target.stat().st_size == 0:
            target.unlink()
            raise RuntimeError("downloaded asset is empty")
        return skill_success("Pirate Nation asset downloaded", file=str(target), asset_descriptor=asset_descriptor(asset_path, target))
    except Exception as exc:
        return skill_exception(exc, message="Failed to download Pirate Nation asset")


if __name__ == "__main__":
    from dcc_mcp_core.skill import run_main
    run_main(main)
