"""
ingestion.py — Camera / video ingestion with FPS normalization and graceful shutdown.
Supports: webcam index (int), video file path (str), RTSP URL (str)
"""
import cv2
import time
import threading
import logging
from typing import Generator, Optional, Tuple, Union

log = logging.getLogger("ingestion")


class CameraIngestion:
    """
    Thread-safe frame generator with FPS normalization and auto-reconnect.
    """

    def __init__(
        self,
        source: Union[int, str],
        target_fps: int = 10,
        reconnect_delay: float = 3.0,
        max_reconnects: int = 10,
    ):
        self.source = source
        self.target_fps = target_fps
        self.reconnect_delay = reconnect_delay
        self.max_reconnects = max_reconnects

        self._cap: Optional[cv2.VideoCapture] = None
        self._stop_event = threading.Event()
        self._frame_interval: float = 1.0 / max(target_fps, 1)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def frames(self) -> Generator[Tuple[int, any], None, None]:
        """
        Yields (frame_index, frame_bgr).
        Normalizes to target_fps by skipping frames.
        Reconnects automatically on camera disconnect.
        """
        reconnects = 0
        frame_index = 0

        while not self._stop_event.is_set():
            self._cap = self._open(self.source)

            if self._cap is None:
                reconnects += 1
                if reconnects > self.max_reconnects:
                    log.error("Max reconnects reached. Stopping ingestion.")
                    return
                log.warning("Reconnect attempt %d/%d in %.1fs …",
                            reconnects, self.max_reconnects, self.reconnect_delay)
                self._stop_event.wait(self.reconnect_delay)
                continue

            reconnects = 0  # reset on successful open
            source_fps = self._cap.get(cv2.CAP_PROP_FPS) or 30.0
            skip = max(1, round(source_fps / self.target_fps))

            log.info("Camera opened: source=%s  native_fps=%.1f  target_fps=%d  frame_skip=%d",
                     self.source, source_fps, self.target_fps, skip)

            n = 0
            last_yield = 0.0

            while not self._stop_event.is_set():
                ret, frame = self._cap.read()
                if not ret:
                    log.warning("Camera read failed — reconnecting …")
                    break

                n += 1
                if n % skip != 0:
                    continue

                # Enforce real-time pacing
                now = time.monotonic()
                elapsed = now - last_yield
                if elapsed < self._frame_interval:
                    time.sleep(self._frame_interval - elapsed)
                last_yield = time.monotonic()

                yield frame_index, frame
                frame_index += 1

            self._release()

    def stop(self) -> None:
        """Signal the generator to stop on the next iteration."""
        self._stop_event.set()
        self._release()
        log.info("Ingestion stopped.")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _open(source: Union[int, str]) -> Optional[cv2.VideoCapture]:
        cap = cv2.VideoCapture(source)
        if not cap.isOpened():
            log.error("Failed to open source: %s", source)
            return None
        return cap

    def _release(self) -> None:
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None
