"""
Object detector using YOLO.
Detects objects with: semantic class, mask, color, surface height, confidence.
"""
import os
import json
import numpy as np
import cv2
from ultralytics import YOLO

from .io import ensure_dir, write_json


class ObjectDetector:
    """
    YOLO-based object detector for spatial memory.
    """

    def __init__(self, model_name: str = "yolov8n.pt", confidence_threshold: float = 0.5):
        """
        Initialize YOLO detector.

        Args:
            model_name: YOLO model name or path (e.g., "yolov8n.pt", "yolov8s.pt", "yolov8m.pt")
            confidence_threshold: Minimum confidence for detection
        """
        self.model = YOLO(model_name)
        self.confidence_threshold = confidence_threshold
        self.class_names = self.model.names

    def detect(self, color_image: np.ndarray, depth_image: np.ndarray | None = None,
               camera_intrinsics: dict | None = None) -> list[dict]:
        """
        Detect objects in RGB image with optional depth information.

        Args:
            color_image: RGB image (H, W, 3) as numpy array
            depth_image: Depth image (H, W) as numpy array, optional
            camera_intrinsics: Dict with fx, fy, cx, cy, optional

        Returns:
            List of detected objects, each containing:
                - id: unique object ID
                - class: semantic class name
                - class_id: YOLO class ID
                - confidence: detection confidence
                - bbox: [x1, y1, x2, y2] pixel coordinates
                - mask: binary mask as list of lists (polygon points)
                - color: average RGB color of the object
                - surface_height: estimated surface height (z coordinate)
                - center_3d: (x, y, z) 3D center position if depth available
        """
        # Run YOLO detection
        results = self.model(color_image, verbose=False)

        objects = []
        obj_id = 0

        for result in results:
            boxes = result.boxes
            masks = result.masks

            if boxes is None:
                continue

            for i, box in enumerate(boxes):
                conf = float(box.conf[0])
                if conf < self.confidence_threshold:
                    continue

                class_id = int(box.cls[0])
                class_name = self.class_names[class_id]

                # Bounding box
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()

                # Get mask polygon
                mask_polygon = []
                if masks is not None:
                    mask_data = masks.data[i].cpu().numpy()
                    # Find contours for mask
                    mask_uint8 = (mask_data * 255).astype(np.uint8)
                    contours, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    if contours:
                        largest_contour = max(contours, key=cv2.contourArea)
                        polygon = largest_contour.squeeze().tolist()
                        if polygon and len(polygon) >= 3:
                            mask_polygon = [[int(p[0]), int(p[1])] for p in polygon]

                # Get average color within bounding box
                x1_int, y1_int, x2_int, y2_int = int(x1), int(y1), int(x2), int(y2)
                x1_int = max(0, x1_int)
                y1_int = max(0, y1_int)
                x2_int = min(color_image.shape[1], x2_int)
                y2_int = min(color_image.shape[0], y2_int)

                roi = color_image[y1_int:y2_int, x1_int:x2_int]
                if roi.size > 0:
                    avg_color = roi.mean(axis=(0, 1)).astype(int).tolist()
                else:
                    avg_color = [0, 0, 0]

                # Calculate surface height (3D position) if depth available
                center_3d = None
                surface_height = None

                if depth_image is not None and camera_intrinsics is not None:
                    # Get center pixel depth
                    cx, cy = int((x1 + x2) / 2), int((y1 + y2) / 2)
                    cy = min(cy, depth_image.shape[0] - 1)
                    cx = min(cx, depth_image.shape[1] - 1)
                    depth_val = depth_image[cy, cx] / 1000.0  # Convert mm to meters

                    # Calculate 3D position
                    fx = camera_intrinsics.get("fx", 525.0)
                    fy = camera_intrinsics.get("fy", 525.0)
                    cx_int = camera_intrinsics.get("cx", 319.5)
                    cy_int = camera_intrinsics.get("cy", 239.5)

                    x_3d = (cx - cx_int) * depth_val / fx
                    y_3d = (cy - cy_int) * depth_val / fy
                    z_3d = depth_val

                    center_3d = [float(x_3d), float(y_3d), float(z_3d)]

                    # Surface height is the z value (height above ground)
                    surface_height = float(z_3d)

                obj = {
                    "id": f"obj_{obj_id:04d}",
                    "class": class_name,
                    "class_id": class_id,
                    "confidence": round(conf, 3),
                    "bbox": [float(x1), float(y1), float(x2), float(y2)],
                    "mask": mask_polygon,
                    "color": avg_color,
                    "center_3d": center_3d,
                    "surface_height": surface_height,
                }

                objects.append(obj)
                obj_id += 1

        return objects

    def detect_from_files(self, color_path: str, depth_path: str | None = None,
                          camera_intrinsics: dict | None = None) -> list[dict]:
        """
        Detect objects from image files.

        Args:
            color_path: Path to RGB image
            depth_path: Path to depth image (optional)
            camera_intrinsics: Camera intrinsic parameters (optional)

        Returns:
            List of detected objects
        """
        color_image = cv2.imread(color_path)
        color_image = cv2.cvtColor(color_image, cv2.COLOR_BGR2RGB)

        depth_image = None
        if depth_path and os.path.exists(depth_path):
            depth_image = cv2.imread(depth_path, cv2.IMREAD_UNCHANGED)

        return self.detect(color_image, depth_image, camera_intrinsics)

    def detect_and_save(self, color_path: str, depth_path: str | None = None,
                        output_path: str | None = None,
                        camera_intrinsics: dict | None = None) -> list[dict]:
        """
        Detect objects and save results to JSON.

        Args:
            color_path: Path to RGB image
            depth_path: Path to depth image (optional)
            output_path: Path to save JSON results (optional)
            camera_intrinsics: Camera intrinsic parameters (optional)

        Returns:
            List of detected objects
        """
        objects = self.detect_from_files(color_path, depth_path, camera_intrinsics)

        if output_path:
            ensure_dir(os.path.dirname(output_path))
            write_json(output_path, objects)

        return objects


def load_detector(model_name: str = "yolov8n.pt", confidence: float = 0.5) -> ObjectDetector:
    """Helper function to create ObjectDetector instance."""
    return ObjectDetector(model_name=model_name, confidence_threshold=confidence)
