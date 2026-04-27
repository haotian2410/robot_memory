import os
import time
import numpy as np

from .io import write_json


class StateExtractor:
    def __init__(self, state_dir: str):
        self.state_dir = state_dir

    def extract(self, voxel_memory, source_frame_ids=None):
        points, colors = voxel_memory.get_point_cloud_numpy()

        if source_frame_ids is None:
            source_frame_ids = []

        if len(points) == 0:
            state = {
                "regions": [],
                "objects": [],
                "frontiers": [],
                "summary": {
                    "status": "empty",
                    "message": "No points extracted from voxel map.",
                },
            }
            self._save_state(state)
            return state

        xyz_min = points.min(axis=0).tolist()
        xyz_max = points.max(axis=0).tolist()
        centroid = points.mean(axis=0).tolist()

        region = {
            "id": "region_001",
            "type": "observed_area",
            "bbox": [xyz_min, xyz_max],
            "centroid": centroid,
            "num_points": int(len(points)),
            "observed": True,
            "source_frame_ids": source_frame_ids,
            "updated_at": time.time(),
            "notes": [
                "This is an automatically extracted coarse region.",
                "No semantic object detector has been attached yet.",
            ],
        }

        state = {
            "regions": [region],
            "objects": [],
            "frontiers": [],
            "summary": {
                "status": "ok",
                "num_regions": 1,
                "num_objects": 0,
                "num_frontiers": 0,
                "num_points": int(len(points)),
            },
        }

        self._save_state(state)
        return state

    def _save_state(self, state):
        write_json(os.path.join(self.state_dir, "regions.json"), state["regions"])
        write_json(os.path.join(self.state_dir, "objects.json"), state["objects"])
        write_json(os.path.join(self.state_dir, "frontiers.json"), state["frontiers"])
        write_json(os.path.join(self.state_dir, "map_state.json"), state)
