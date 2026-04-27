import json
import os
from pathlib import Path
import numpy as np


def ensure_dir(path: str):
    Path(path).mkdir(parents=True, exist_ok=True)


def load_pose(path: str) -> np.ndarray:
    pose = np.load(path)

    if pose.shape != (4, 4):
        raise ValueError(f"pose must be 4x4, got {pose.shape}")

    return pose.astype(np.float64)


def list_frames(frames_dir: str):
    """
    Expected files:
      000001.color.png
      000001.depth.png
      000001.pose.npy
    """
    frames = []

    for color_path in sorted(Path(frames_dir).glob("*.color.png")):
        stem = color_path.name.replace(".color.png", "")
        depth_path = Path(frames_dir) / f"{stem}.depth.png"
        pose_path = Path(frames_dir) / f"{stem}.pose.npy"

        if not depth_path.exists():
            raise FileNotFoundError(f"Missing depth file: {depth_path}")

        if not pose_path.exists():
            raise FileNotFoundError(f"Missing pose file: {pose_path}")

        frames.append(
            {
                "frame_id": stem,
                "color_path": str(color_path),
                "depth_path": str(depth_path),
                "pose_path": str(pose_path),
            }
        )

    return frames


def write_json(path: str, data):
    ensure_dir(os.path.dirname(path))

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def read_json(path: str, default=None):
    if not os.path.exists(path):
        return default

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_text(path: str, text: str):
    ensure_dir(os.path.dirname(path))

    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def read_text(path: str, default: str = "") -> str:
    if not os.path.exists(path):
        return default

    with open(path, "r", encoding="utf-8") as f:
        return f.read()
