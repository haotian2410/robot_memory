import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from spatial_memory.config import load_config
from spatial_memory.query_engine import SpatialQueryEngine


def main():
    cfg = load_config("config.yaml")

    if len(sys.argv) < 2:
        question = "overview"
    else:
        question = " ".join(sys.argv[1:])

    engine = SpatialQueryEngine(
        state_dir=cfg.paths.state_dir,
        wiki_dir=cfg.paths.wiki_dir,
    )

    answer = engine.query(question)
    print(answer)


if __name__ == "__main__":
    main()
