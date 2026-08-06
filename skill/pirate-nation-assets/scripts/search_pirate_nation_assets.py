from dcc_mcp_core.skill import skill_entry, skill_exception, skill_success

from _pirate_nation import COLLECTIONS, search


@skill_entry
def main(collection, query="", formats=None, limit=20, **_):
    try:
        if collection not in COLLECTIONS:
            raise ValueError("unsupported collection")
        return skill_success("Pirate Nation assets searched", **search(collection, query, formats, limit))
    except Exception as exc:
        return skill_exception(exc, message="Failed to search Pirate Nation assets")


if __name__ == "__main__":
    from dcc_mcp_core.skill import run_main
    run_main(main)
