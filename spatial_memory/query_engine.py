import os
from .io import read_json, read_text


class SpatialQueryEngine:
    def __init__(self, state_dir: str, wiki_dir: str):
        self.state_dir = state_dir
        self.wiki_dir = wiki_dir

    def query(self, question: str) -> str:
        question_lower = question.lower()

        if "region" in question_lower or "区域" in question:
            return self._answer_regions()

        if "object" in question_lower or "物体" in question:
            return self._answer_objects()

        if "frontier" in question_lower or "未探索" in question:
            return self._answer_frontiers()

        return self._answer_overview()

    def _answer_overview(self) -> str:
        overview = read_text(
            os.path.join(self.wiki_dir, "map_overview.md"),
            default="No map overview available. Run ingest and wiki update first.",
        )
        return overview

    def _answer_regions(self) -> str:
        regions = read_json(
            os.path.join(self.state_dir, "regions.json"),
            default=[],
        )

        if not regions:
            return "No regions available."

        lines = ["# Regions"]

        for r in regions:
            lines.append("")
            lines.append(f"## {r.get('id')}")
            lines.append(f"- bbox: {r.get('bbox')}")
            lines.append(f"- centroid: {r.get('centroid')}")
            lines.append(f"- num_points: {r.get('num_points')}")
            lines.append(f"- source_frame_ids: {r.get('source_frame_ids')}")

        return "\n".join(lines)

    def _answer_objects(self) -> str:
        objects = read_json(
            os.path.join(self.state_dir, "objects.json"),
            default=[],
        )

        if not objects:
            return "No objects available. Attach an object detector or semantic segmentation module first."

        lines = ["# Objects"]

        for obj in objects:
            lines.append("")
            lines.append(f"## {obj.get('id')}")
            lines.append(f"- class: {obj.get('class')}")
            lines.append(f"- centroid: {obj.get('centroid')}")
            lines.append(f"- confidence: {obj.get('confidence')}")

        return "\n".join(lines)

    def _answer_frontiers(self) -> str:
        frontiers = read_json(
            os.path.join(self.state_dir, "frontiers.json"),
            default=[],
        )

        if not frontiers:
            return "No frontiers available."

        lines = ["# Frontiers"]

        for f in frontiers:
            lines.append("")
            lines.append(f"## {f.get('id')}")
            lines.append(f"- centroid: {f.get('centroid')}")
            lines.append(f"- direction: {f.get('direction')}")

        return "\n".join(lines)