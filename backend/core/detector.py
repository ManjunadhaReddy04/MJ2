"""YOLOv8 object detection wrapper for traffic vehicle detection."""

import logging
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)


class VehicleDetector:
    """
    Wraps Ultralytics YOLOv8 for vehicle and pedestrian detection.
    Filters results to traffic-relevant classes only.
    """

    # COCO class names for traffic-relevant objects
    CLASS_NAMES = {
        0: "person",
        1: "bicycle",
        2: "car",
        3: "motorcycle",
        5: "bus",
        7: "truck",
    }

    def __init__(
        self,
        model_path: str = "yolov8n.pt",
        confidence: float = 0.4,
        iou_threshold: float = 0.5,
        classes: Optional[list[int]] = None,
        device: str = "",  # auto-detect: '' for auto, 'cpu', 'cuda:0'
    ):
        self.model_path = model_path
        self.confidence = confidence
        self.iou_threshold = iou_threshold
        self.classes = classes or [0, 1, 2, 3, 5, 7]
        self.device = device
        self.model = None

    def load(self):
        """Load the YOLO model. Called lazily on first detection."""
        try:
            from ultralytics import YOLO
            logger.info(f"Loading YOLO model: {self.model_path}")
            self.model = YOLO(self.model_path)
            logger.info(f"YOLO model loaded successfully on device: {self.device or 'auto'}")
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            raise

    def detect(self, frame: np.ndarray) -> list[dict]:
        """
        Run detection on a single frame.

        Args:
            frame: BGR image as numpy array (H, W, C)

        Returns:
            List of detection dicts with keys:
                - bbox: [x1, y1, x2, y2]
                - confidence: float
                - class_id: int
                - class_name: str
        """
        if self.model is None:
            self.load()

        results = self.model.predict(
            source=frame,
            conf=self.confidence,
            iou=self.iou_threshold,
            classes=self.classes,
            device=self.device or None,
            verbose=False,
        )

        detections = []
        for result in results:
            if result.boxes is None:
                continue

            boxes = result.boxes
            for i in range(len(boxes)):
                bbox = boxes.xyxy[i].cpu().numpy().tolist()
                conf = float(boxes.conf[i].cpu().numpy())
                cls_id = int(boxes.cls[i].cpu().numpy())
                cls_name = self.CLASS_NAMES.get(cls_id, f"class_{cls_id}")

                detections.append({
                    "bbox": [round(c, 1) for c in bbox],
                    "confidence": round(conf, 4),
                    "class_id": cls_id,
                    "class_name": cls_name,
                })

        return detections

    def detect_batch(self, frames: list[np.ndarray]) -> list[list[dict]]:
        """Run detection on a batch of frames."""
        return [self.detect(frame) for frame in frames]

    @staticmethod
    def get_vehicle_detections(detections: list[dict]) -> list[dict]:
        """Filter detections to only vehicle classes (car, motorcycle, bus, truck)."""
        vehicle_classes = {2, 3, 5, 7}
        return [d for d in detections if d["class_id"] in vehicle_classes]

    @staticmethod
    def get_pedestrian_detections(detections: list[dict]) -> list[dict]:
        """Filter detections to only pedestrian class."""
        return [d for d in detections if d["class_id"] == 0]
