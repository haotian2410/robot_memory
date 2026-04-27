"""
Generate realistic synthetic RGB-D + pose test data.
Simulates a camera moving through a room-like scene.
Format: TUM RGB-D dataset style.
"""
import os
import sys
import numpy as np
from PIL import Image
import math


def create_room_scene():
    """
    Create a simple room scene with walls, floor, and objects.
    Returns depth and color arrays.
    """
    pass  # We'll generate procedurally


def generate_depth_map_simple(width, height, fx, fy, cx, cy):
    """
    Generate a realistic depth map with room-like structures.
    """
    depth = np.ones((height, width), dtype=np.float32) * 4.0  # default 4m

    # Floor plane (at z=0, camera at y=1.6m)
    # For pixels where ray hits floor
    pass


def main():
    output_dir = "memory/raw/frames"
    num_frames = 30
    width, height = 640, 480
    fx, fy = 525.0, 525.0
    cx, cy = 319.5, 239.5

    os.makedirs(output_dir, exist_ok=True)

    # Camera trajectory: move forward and turn slightly
    # Start at (0, 1.6, 0), looking at +Z, moving along X
    trajectory = []
    for i in range(num_frames):
        t = i * 0.15  # time
        x = t * 0.3  # move along X
        z = t * 0.1  # slight forward
        angle = t * 0.1  # slight rotation

        # Camera position (robot at height 1.6m)
        pos = np.array([x, 1.6, z])

        # Rotation matrix (looking forward +Z, with yaw)
        cos_a, sin_a = np.cos(angle), np.sin(angle)
        # Camera looking direction: rotate around Y
        # Base direction (0, 0, 1), apply yaw
        dir_x = sin_a
        dir_z = cos_a

        # Build pose (camera to world)
        # Camera at pos, looking in direction dir
        # Forward vector (0, 0, 1) rotated by yaw
        R = np.array([
            [cos_a, 0, sin_a],
            [0, 1, 0],
            [-sin_a, 0, cos_a]
        ])

        # Translation: camera position
        T = np.eye(4)
        T[:3, :3] = R
        T[:3, 3] = pos

        trajectory.append(T)

    # Scene parameters
    room_width = 5.0
    room_depth = 8.0
    wall_height = 3.0

    for i in range(num_frames):
        frame_id = f"{i+1:06d}"

        # Generate RGB
        rgb = np.zeros((height, width, 3), dtype=np.uint8)

        # Generate depth map by ray casting simple room
        depth = np.zeros((height, width), dtype=np.float32)

        pose = trajectory[i]
        cam_pos = pose[:3, 3]
        R = pose[:3, :3]

        for py in range(height):
            for px in range(width):
                # Ray direction in camera frame
                x = (px - cx) / fx
                y = (py - cy) / fy
                z = 1.0
                ray_cam = np.array([x, y, z])
                ray_cam = ray_cam / np.linalg.norm(ray_cam)

                # Transform to world frame
                ray_world = R @ ray_cam

                # Simple room intersection
                t = float('inf')

                # Floor at y=0
                if ray_world[1] < -0.01:
                    t_floor = (0 - cam_pos[1]) / ray_world[1]
                    if t_floor > 0 and t_floor < t:
                        t = t_floor

                # Back wall at z=room_depth
                if ray_world[2] > 0.01:
                    t_wall = (room_depth - cam_pos[2]) / ray_world[2]
                    if t_wall > 0 and t_wall < t:
                        t = t_wall

                # Left wall at x=0
                if ray_world[0] < -0.01:
                    t_wall = (0 - cam_pos[0]) / ray_world[0]
                    if t_wall > 0 and t_wall < t:
                        t = t_wall

                # Right wall at x=room_width
                if ray_world[0] > 0.01:
                    t_wall = (room_width - cam_pos[0]) / ray_world[0]
                    if t_wall > 0 and t_wall < t:
                        t = t_wall

                if t < 100:
                    depth[py, px] = t
                else:
                    depth[py, px] = 4.0  # max depth

                # Simple RGB based on depth and surface
                if abs(t - 4.0) > 0.1:  # hit something
                    if t_floor > 0 and abs(t - t_floor) < 0.01:
                        # Floor - checkerboard pattern
                        hit = cam_pos + t * ray_world
                        checker = (int(hit[0] * 2) + int(hit[2] * 2)) % 2
                        if checker:
                            rgb[py, px] = [180, 140, 100]  # brown
                        else:
                            rgb[py, px] = [200, 200, 200]  # light gray
                    else:
                        # Walls - gray
                        rgb[py, px] = [150, 150, 150]
                else:
                    # Background - dark
                    rgb[py, px] = [50, 50, 60]

        # Add a simple table object (at x=2, z=3)
        table_pos = np.array([2.0, 0.0, 4.0])
        table_size = np.array([0.8, 0.75, 0.5])  # width, height, depth

        # Project table to image
        for py in range(height):
            for px in range(width):
                x = (px - cx) / fx
                y = (py - cy) / fy
                z = 1.0
                ray_cam = np.array([x, y, z])
                ray_cam = ray_cam / np.linalg.norm(ray_cam)
                ray_world = R @ ray_cam

                t = float('inf')

                # Table top at y=table_size[1]
                if ray_world[1] < -0.01:
                    t_top = (table_size[1] - cam_pos[1]) / ray_world[1]
                    if t_top > 0 and t_top < t:
                        hit = cam_pos + t_top * ray_world
                        # Check if within table bounds
                        if (abs(hit[0] - table_pos[0]) < table_size[0]/2 and
                            abs(hit[2] - table_pos[2]) < table_size[2]/2):
                            t = t_top
                            depth[py, px] = t
                            rgb[py, px] = [139, 90, 43]  # wood brown

        # Save files
        Image.fromarray(rgb).save(os.path.join(output_dir, f"{frame_id}.color.png"))
        depth_uint16 = (depth * 1000).astype(np.uint16)
        Image.fromarray(depth_uint16).save(os.path.join(output_dir, f"{frame_id}.depth.png"))
        np.save(os.path.join(output_dir, f"{frame_id}.pose.npy"), pose)

        if (i + 1) % 5 == 0:
            print(f"Generated frame {i+1}/{num_frames}")

    print(f"\nTest data saved to: {output_dir}")
    print(f"Total frames: {num_frames}")
    print(f"Camera trajectory: {num_frames} frames moving through room")
    print(f"Objects: floor, 4 walls, 1 table")


if __name__ == "__main__":
    main()