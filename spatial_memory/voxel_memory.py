import os
import numpy as np
import open3d as o3d

from .io import ensure_dir


class VoxelTSDFMemory:
    def __init__(
        self,
        camera_config,
        depth_config,
        voxel_config,
        device: str = "CPU:0",
    ):
        self.camera = camera_config
        self.depth = depth_config
        self.voxel = voxel_config
        self.device = o3d.core.Device(device)

        self.vbg = o3d.t.geometry.VoxelBlockGrid(
            attr_names=("tsdf", "weight", "color"),
            attr_dtypes=(
                o3d.core.float32,
                o3d.core.float32,
                o3d.core.float32,
            ),
            attr_channels=((1,), (1,), (3,)),
            voxel_size=self.voxel.size,
            block_resolution=self.voxel.block_resolution,
            block_count=self.voxel.block_count,
            device=self.device,
        )

    def intrinsic_tensor(self):
        c = self.camera

        return o3d.core.Tensor(
            [
                [c.fx, 0.0, c.cx],
                [0.0, c.fy, c.cy],
                [0.0, 0.0, 1.0],
            ],
            dtype=o3d.core.float64,
            device=self.device,
        )

    def integrate_frame(
        self,
        color_path: str,
        depth_path: str,
        pose_c2w: np.ndarray,
    ):
        """
        pose_c2w:
          4x4 camera-to-world matrix.
          Unit: meters.
        """

        color = o3d.t.io.read_image(color_path).to(self.device)
        depth = o3d.t.io.read_image(depth_path).to(self.device)

        intrinsic = self.intrinsic_tensor()

        # Open3D integration expects world-to-camera.
        extrinsic_w2c = np.linalg.inv(pose_c2w)

        extrinsic = o3d.core.Tensor(
            extrinsic_w2c,
            dtype=o3d.core.float64,
            device=self.device,
        )

        block_coords = self.vbg.compute_unique_block_coordinates(
            depth,
            intrinsic,
            extrinsic,
            self.depth.scale,
            self.depth.max,
        )

        self.vbg.hashmap().activate(block_coords)

        self.vbg.integrate(
            block_coords,
            depth,
            color,
            intrinsic,
            extrinsic,
            self.depth.scale,
            self.depth.max,
        )

    def save(self, world_dir: str):
        ensure_dir(world_dir)
        path = os.path.join(world_dir, "voxel_tsdf.npz")
        self.vbg.save(path)
        return path

    @classmethod
    def load(cls, world_dir: str, camera_config, depth_config, voxel_config, device: str = "CPU:0"):
        """
        Load voxel map from saved file.
        Returns new VoxelTSDFMemory instance with restored map.
        """
        instance = cls(camera_config, depth_config, voxel_config, device)
        path = os.path.join(world_dir, "voxel_tsdf.npz")
        if os.path.exists(path):
            instance.vbg = o3d.t.geometry.VoxelBlockGrid.load(path)
        return instance

    def export_point_cloud(self, world_dir: str):
        ensure_dir(world_dir)
        path = os.path.join(world_dir, "points.ply")

        pcd = self.vbg.extract_point_cloud().to_legacy()
        o3d.io.write_point_cloud(path, pcd)

        return path

    def export_mesh(self, world_dir: str):
        ensure_dir(world_dir)
        path = os.path.join(world_dir, "mesh.ply")

        mesh = self.vbg.extract_triangle_mesh().to_legacy()
        o3d.io.write_triangle_mesh(path, mesh)

        return path

    def get_point_cloud_numpy(self):
        """
        Used by state_extractor.
        Returns:
          points: Nx3 numpy array
          colors: Nx3 numpy array
        """
        pcd = self.vbg.extract_point_cloud().to_legacy()

        points = np.asarray(pcd.points)
        colors = np.asarray(pcd.colors)

        return points, colors
