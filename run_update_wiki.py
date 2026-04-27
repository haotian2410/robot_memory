import os

from spatial_memory.config import load_config
from spatial_memory.io import read_json, ensure_dir
from spatial_memory.wiki_updater import SpatialWikiUpdater
from spatial_memory.llm_client import MiniMaxClient


def main():
    cfg = load_config("config.yaml")

    ensure_dir(cfg.paths.wiki_dir)
    ensure_dir(os.path.join(cfg.paths.wiki_dir, "regions"))
    ensure_dir(os.path.join(cfg.paths.wiki_dir, "objects"))

    map_state_path = os.path.join(cfg.paths.state_dir, "map_state.json")
    map_state = read_json(map_state_path)

    if map_state is None:
        raise RuntimeError(
            f"Missing {map_state_path}. Run run_ingest.py first."
        )

    llm = MiniMaxClient(model="MiniMax-M2.7", max_tokens=1024)

    updater = SpatialWikiUpdater(
        wiki_dir=cfg.paths.wiki_dir,
        llm_client=llm,
    )

    updater.update_all(map_state)

    print("Wiki updated:")
    print(f"- {cfg.paths.wiki_dir}/map_overview.md")
    print(f"- {cfg.paths.wiki_dir}/regions/")
    print(f"- {cfg.paths.wiki_dir}/objects/")


if __name__ == "__main__":
    main()