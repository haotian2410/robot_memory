from dataclasses import dataclass
import yaml


@dataclass
class CameraConfig:
    width: int
    height: int
    fx: float
    fy: float
    cx: float
    cy: float


@dataclass
class DepthConfig:
    scale: float
    max: float


@dataclass
class VoxelConfig:
    size: float
    block_resolution: int
    block_count: int


@dataclass
class PathConfig:
    raw_frames_dir: str
    world_dir: str
    state_dir: str
    wiki_dir: str


@dataclass
class AppConfig:
    camera: CameraConfig
    depth: DepthConfig
    voxel: VoxelConfig
    paths: PathConfig


def load_config(path: str = "config.yaml") -> AppConfig:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    return AppConfig(
        camera=CameraConfig(**data["camera"]),
        depth=DepthConfig(**data["depth"]),
        voxel=VoxelConfig(**data["voxel"]),
        paths=PathConfig(**data["paths"]),
    )
