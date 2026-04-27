from spatial_memory.object_detector import ObjectDetector

detector = ObjectDetector("yolov8n.pt", 0.5)
print("YOLO model loaded successfully")
print("Sample classes:", list(detector.class_names.values())[:5])
