from spatial_memory.config import load_config
from spatial_memory.io import list_frames, load_pose, ensure_dir
from spatial_memory.voxel_memory import VoxelTSDFMemory
from spatial_memory.state_extractor import StateExtractor


def main():
    cfg = load_config("config.yaml")

    ensure_dir(cfg.paths.world_dir)
    ensure_dir(cfg.paths.state_dir)

    frames = list_frames(cfg.paths.raw_frames_dir)

    if not frames:
        raise RuntimeError(f"No frames found in {cfg.paths.raw_frames_dir}")

    memory = VoxelTSDFMemory(
        camera_config=cfg.camera,
        depth_config=cfg.depth,
        voxel_config=cfg.voxel,
    )

    source_frame_ids = []

    for frame in frames:
        print(f"Integrating frame: {frame['frame_id']}")

        pose_c2w = load_pose(frame["pose_path"])

        memory.integrate_frame(
            color_path=frame["color_path"],
            depth_path=frame["depth_path"],
            pose_c2w=pose_c2w,
        )

        source_frame_ids.append(frame["frame_id"])

    tsdf_path = memory.save(cfg.paths.world_dir)
    points_path = memory.export_point_cloud(cfg.paths.world_dir)
    mesh_path = memory.export_mesh(cfg.paths.world_dir)

    extractor = StateExtractor(cfg.paths.state_dir)
    state = extractor.extract(
        voxel_memory=memory,
        source_frame_ids=source_frame_ids,
    )

    print("Saved:")
    print(f"- {tsdf_path}")
    print(f"- {points_path}")
    print(f"- {mesh_path}")
    print(f"- {cfg.paths.state_dir}/map_state.json")
    print("")
    print("State summary:")
    print(state["summary"])


if __name__ == "__main__":
    main()
