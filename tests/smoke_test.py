import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill" / "pirate-nation-assets"
SCRIPTS = SKILL / "scripts"


def load(name):
    sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def main():
    from dcc_mcp_core import validate_skill
    report = validate_skill(str(SKILL))
    assert not report.has_errors, report
    common = load("_pirate_nation")
    assert common.validate_path("Logos/logo.svg") == "Logos/logo.svg"
    try:
        common.validate_path("../LICENSE")
        raise AssertionError("path traversal accepted")
    except ValueError:
        pass
    descriptor = load("download_pirate_nation_asset").asset_descriptor("Logos/logo.svg", "C:/tmp/logo.svg")
    assert descriptor["attribution"]["license_spdx"] == "CC0-1.0"
    assert descriptor["extra"]["revision"] == common.REVISION


if __name__ == "__main__":
    main()
