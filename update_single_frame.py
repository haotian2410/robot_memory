"""
增量更新单帧数据到体素地图并维护Wiki。

用法:
    python update_single_frame.py <color_path> <depth_path> <pose_path> [--no-detect]

示例:
    python update_single_frame.py frame.color.png frame.depth.png frame.pose.npy

该脚本会:
    1. 加载现有体素地图(如果存在)
    2. 融合新帧
    3. 保存更新后的地图
    4. 检测物体(默认开启)
    5. 提取几何状态
    6. 增量更新Wiki
"""
import os
import sys
import json
import time
import argparse

from spatial_memory.config import load_config
from spatial_memory.voxel_memory import VoxelTSDFMemory
from spatial_memory.state_extractor import StateExtractor
from spatial_memory.wiki_updater import SpatialWikiUpdater
from spatial_memory.llm_client import MiniMaxClient
from spatial_memory.object_detector import ObjectDetector
from spatial_memory.io import ensure_dir, read_json, write_json


def load_or_create_memory(cfg):
    """加载现有地图或创建新地图"""
    world_path = cfg.paths.world_dir

    if os.path.exists(os.path.join(world_path, "voxel_tsdf.npz")):
        print("Loading existing voxel map...")
        memory = VoxelTSDFMemory.load(
            world_dir=world_path,
            camera_config=cfg.camera,
            depth_config=cfg.depth,
            voxel_config=cfg.voxel,
        )
    else:
        print("Creating new voxel map...")
        ensure_dir(world_path)
        memory = VoxelTSDFMemory(
            camera_config=cfg.camera,
            depth_config=cfg.depth,
            voxel_config=cfg.voxel,
        )

    return memory


def detect_objects(color_path: str, depth_path: str, cfg) -> list:
    """使用YOLO检测物体"""
    print("Detecting objects with YOLO...")

    detector = ObjectDetector(model_name="yolov8n.pt", confidence_threshold=0.5)

    camera_intrinsics = {
        "fx": cfg.camera.fx,
        "fy": cfg.camera.fy,
        "cx": cfg.camera.cx,
        "cy": cfg.camera.cy,
    }

    objects = detector.detect_from_files(
        color_path=color_path,
        depth_path=depth_path,
        camera_intrinsics=camera_intrinsics,
    )

    print(f"Detected {len(objects)} objects")
    return objects


def update_wiki_incremental(map_state, wiki_dir, objects):
    """增量更新Wiki - 只更新有变化的区域和物体"""
    llm = MiniMaxClient(model="MiniMax-M2.7", max_tokens=1024)
    updater = SpatialWikiUpdater(wiki_dir=wiki_dir, llm_client=llm)

    # 读取现有状态对比
    existing_state_path = os.path.join(wiki_dir, "last_state.json")
    existing_state = read_json(existing_state_path, default=None)

    if existing_state is None:
        # 首次运行，全量更新
        print("First update - full wiki build...")
        updater.update_all(map_state, objects)
        changed = True
    else:
        # 增量更新 - 检查变化
        changed = False

        # 检查区域变化
        old_regions = {r["id"]: r for r in existing_state.get("regions", [])}
        new_regions = {r["id"]: r for r in map_state.get("regions", [])}

        for region_id, new_region in new_regions.items():
            if region_id not in old_regions or old_regions[region_id] != new_region:
                changed = True
                print(f"Region {region_id} changed, updating wiki...")
                updater.update_region_page(new_region)

        # 检查新增区域
        for region_id in new_regions:
            if region_id not in old_regions:
                changed = True
                print(f"New region {region_id}, creating wiki page...")
                updater.update_region_page(new_region)

        # 检查物体变化
        old_objects = {o["id"]: o for o in existing_state.get("objects", [])}
        new_objects = {o["id"]: o for o in objects}

        for obj_id, new_obj in new_objects.items():
            if obj_id not in old_objects or old_objects[obj_id] != new_obj:
                changed = True
                print(f"Object {obj_id} ({new_obj.get('class')}) changed, updating wiki...")
                updater.update_object_page(new_obj)

        # 检查新增物体
        for obj_id in new_objects:
            if obj_id not in old_objects:
                changed = True
                print(f"New object {obj_id} ({new_objects[obj_id].get('class')}), creating wiki page...")
                updater.update_object_page(new_objects[obj_id])

        # 更新概览(如果有任何变化)
        if changed:
            updater.update_map_overview(map_state, objects)

    # 保存当前状态
    ensure_dir(wiki_dir)
    current_state = dict(map_state)
    current_state["objects"] = objects
    with open(existing_state_path, "w", encoding="utf-8") as f:
        json.dump(current_state, f, ensure_ascii=False, indent=2)

    return changed


def main():
    parser = argparse.ArgumentParser(description="Incrementally update voxel map and wiki")
    parser.add_argument("color_path", help="Path to RGB image")
    parser.add_argument("depth_path", help="Path to depth image")
    parser.add_argument("pose_path", help="Path to pose .npy file")
    parser.add_argument("--no-detect", action="store_true", help="Skip object detection")

    args = parser.parse_args()

    # 验证输入文件
    for p in [args.color_path, args.depth_path, args.pose_path]:
        if not os.path.exists(p):
            print(f"Error: File not found: {p}")
            sys.exit(1)

    # 加载配置
    cfg = load_config("config.yaml")

    # 加载或创建体素地图
    memory = load_or_create_memory(cfg)

    # 加载pose
    pose_c2w = np.load(args.pose_path)
    if pose_c2w.shape != (4, 4):
        print(f"Error: pose must be 4x4 matrix, got shape: {pose_c2w.shape}")
        sys.exit(1)

    # 融合新帧
    print(f"Integrating frame: {os.path.basename(args.color_path)}")
    memory.integrate_frame(
        color_path=args.color_path,
        depth_path=args.depth_path,
        pose_c2w=pose_c2w.astype(np.float64),
    )

    # 保存更新后的地图
    voxel_path = memory.save(cfg.paths.world_dir)
    print(f"Voxel map saved: {voxel_path}")

    # 检测物体
    objects = []
    if not args.no_detect:
        objects = detect_objects(args.color_path, args.depth_path, cfg)

        # 保存物体检测结果
        if objects:
            objects_path = os.path.join(cfg.paths.state_dir, "objects.json")
            write_json(objects_path, objects)
            print(f"Objects saved: {objects_path}")

    # 提取状态
    extractor = StateExtractor(cfg.paths.state_dir)

    # 获取已有的source_frame_ids
    state_path = os.path.join(cfg.paths.state_dir, "map_state.json")
    existing_state = read_json(state_path, default=None)

    if existing_state and "source_frame_ids" in existing_state.get("regions", [{}])[0]:
        # 追加新的frame_id
        frame_id = os.path.basename(args.color_path).replace(".color.png", "")
        existing_source_ids = existing_state["regions"][0].get("source_frame_ids", [])
        if frame_id not in existing_source_ids:
            existing_source_ids.append(frame_id)
    else:
        frame_id = os.path.basename(args.color_path).replace(".color.png", "")
        existing_source_ids = [frame_id]

    state = extractor.extract(memory, source_frame_ids=existing_source_ids)
    print(f"State extracted: {state['summary']}")

    # 增量更新Wiki
    ensure_dir(cfg.paths.wiki_dir)
    changed = update_wiki_incremental(state, cfg.paths.wiki_dir, objects)

    if changed:
        print("Wiki updated.")
    else:
        print("No changes detected, wiki unchanged.")


if __name__ == "__main__":
    import numpy as np
    main()