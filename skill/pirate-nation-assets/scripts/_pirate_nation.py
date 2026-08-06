import json
import os
import urllib.parse
import urllib.request


OWNER = "proofofplay"
REPO = "piratenation-art"
REVISION = "2bcf5e2924cc0ff5d75879cd4dbfb7dadcdfb197"
LICENSE = "CC0-1.0"
COLLECTIONS = {
    "combat-cards": "Combat Cards",
    "founders-pirate-nft": "Founder's Pirate NFT",
    "voxel-game-assets": "Voxel Game Assets",
    "logos": "Logos",
}


def _request_json(url):
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "dcc-mcp-pirate-nation/0.1"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def _tree_sha(path):
    url = "https://api.github.com/repos/{}/{}/git/trees/{}".format(OWNER, REPO, REVISION)
    for item in _request_json(url).get("tree", []):
        if item.get("type") == "tree" and item.get("path") == path:
            return item["sha"]
    raise RuntimeError("collection tree not found: {}".format(path))


def search(collection, query="", formats=None, limit=20):
    root = COLLECTIONS[collection]
    sha = _tree_sha(root)
    url = "https://api.github.com/repos/{}/{}/git/trees/{}?recursive=1".format(OWNER, REPO, sha)
    payload = _request_json(url)
    query = query.casefold().strip()
    wanted = set(item.lower().lstrip(".") for item in (formats or []))
    matches = []
    for item in payload.get("tree", []):
        if item.get("type") != "blob":
            continue
        path = root + "/" + item["path"]
        extension = os.path.splitext(path)[1].lower().lstrip(".")
        if query and query not in path.casefold():
            continue
        if wanted and extension not in wanted:
            continue
        matches.append({"path": path, "format": extension or "unknown", "size": item.get("size"), "source_url": source_url(path), "license_spdx": LICENSE})
        if len(matches) >= limit:
            break
    return {"revision": REVISION, "collection": collection, "results": matches, "truncated": bool(payload.get("truncated"))}


def source_url(path):
    return "https://github.com/{}/{}/blob/{}/{}".format(OWNER, REPO, REVISION, urllib.parse.quote(path, safe="/"))


def media_url(path):
    return "https://media.githubusercontent.com/media/{}/{}/{}/{}".format(OWNER, REPO, REVISION, urllib.parse.quote(path, safe="/"))


def validate_path(path):
    normalized = path.replace("\\", "/").strip("/")
    if not normalized or normalized.startswith(".") or ".." in normalized.split("/"):
        raise ValueError("asset_path must be a repository-relative path")
    if normalized.split("/", 1)[0] not in COLLECTIONS.values():
        raise ValueError("asset_path must belong to a supported Pirate Nation collection")
    return normalized
