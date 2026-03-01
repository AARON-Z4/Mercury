"""
detector.py — YOLOv8 person detection wrapper.
Returns bounding boxes for class 0 (person) only.
"""
import logging
import numpy as np
from typing import List, Dict, Any
from dataclasses import dataclass, field

log = logging.getLogger("detector")

PERSON_CLASS_ID = 0


@dataclass
class BBox:
    x1: float
    y1: float
    x2: float
    y2: float
    conf: float

    @property
    def width(self) -> float:
        return self.x2 - self.x1

    @property
    def height(self) -> float:
        return self.y2 - self.y1

    @property
    def centroid(self) -> tuple:
        return (int((self.x1 + self.x2) / 2), int((self.y1 + self.y2) / 2))

    def to_xyxy(self) -> List[float]:
        return [self.x1, self.y1, self.x2, self.y2]


class PersonDetector:
    """
    Thin YOLOv8 wrapper. Loads model once, reuses for all frames.
    Filters to person class only. Configurable confidence threshold.
    """

    def __init__(self, model_name: str = "yolov8n.pt", conf_threshold: float = 0.40):
        self.conf_threshold = conf_threshold
        self._model = None
        self._model_name = model_name
        self._load_model()

    def _load_model(self) -> None:
        try:
            from ultralytics import YOLO
            self._model = YOLO(self._model_name)
            log.info("YOLOv8 model loaded: %s", self._model_name)
        except Exception as exc:
            log.error("Failed to load YOLO model: %s", exc)
            raise RuntimeError(f"YOLOv8 load failed: {exc}") from exc

    def detect(self, frame: np.ndarray) -> List[BBox]:
        """
        Run inference on a single frame.
        Returns list of BBox objects for detected persons only.
        """
        if self._model is None:
            return []

        try:
            results = self._model.predict(
                frame,
                classes=[PERSON_CLASS_ID],
                conf=self.conf_threshold,
                verbose=False,
            )
        except Exception as exc:
            log.warning("Inference error: %s", exc)
            return []

        boxes: List[BBox] = []
        result = results[0]

        if result.boxes is None:
            return []

        for box in result.boxes:
            conf = float(box.conf[0])
            if conf < self.conf_threshold:
                continue
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            boxes.append(BBox(x1=x1, y1=y1, x2=x2, y2=y2, conf=conf))

        return boxes
