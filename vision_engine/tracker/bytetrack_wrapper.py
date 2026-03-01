"""
tracker/bytetrack_wrapper.py — ByteTrack integration via ultralytics.
Accepts raw frames + prior YOLO results and returns track IDs.
"""
import logging
import numpy as np
from dataclasses import dataclass
from typing import List, Optional

log = logging.getLogger("tracker")


@dataclass
class Track:
    track_id: int
    x1: float
    y1: float
    x2: float
    y2: float
    conf: float

    @property
    def centroid(self):
        return (int((self.x1 + self.x2) / 2), int((self.y1 + self.y2) / 2))

    @property
    def bbox_xyxy(self):
        return [self.x1, self.y1, self.x2, self.y2]


class ByteTracker:
    """
    Wraps ultralytics ByteTrack (via model.track).
    Persists track state across frames using persist=True.
    """

    def __init__(self, model_name: str = "yolov8n.pt", conf_threshold: float = 0.40):
        self._model = None
        self._model_name = model_name
        self.conf_threshold = conf_threshold
        self._load()

    def _load(self) -> None:
        try:
            from ultralytics import YOLO
            self._model = YOLO(self._model_name)
            log.info("ByteTracker model loaded: %s", self._model_name)
        except Exception as exc:
            log.error("ByteTracker load failed: %s", exc)
            raise

    def update(self, frame: np.ndarray) -> List[Track]:
        """
        Run tracking on a single frame.
        Returns list of active Track objects.
        """
        if self._model is None:
            return []

        try:
            results = self._model.track(
                frame,
                persist=True,
                tracker="bytetrack.yaml",
                classes=[0],            # person only
                conf=self.conf_threshold,
                verbose=False,
            )
        except Exception as exc:
            log.warning("Tracking error: %s", exc)
            return []

        tracks: List[Track] = []
        result = results[0]

        if result.boxes is None or result.boxes.id is None:
            return []

        for box, tid in zip(result.boxes, result.boxes.id):
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = float(box.conf[0])
            tracks.append(Track(
                track_id=int(tid),
                x1=x1, y1=y1, x2=x2, y2=y2,
                conf=conf,
            ))

        return tracks
