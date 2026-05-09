"""Camera service with automatic platform detection.

Selects PiCameraService on Raspberry Pi (if picamera2 available),
falls back to OpenCVCameraService on all other platforms.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional, Tuple

import numpy as np

from utils.logger import logger
from utils.platform_utils import is_raspberry_pi


# ------------------------------------------------------------------ #
# Abstract base
# ------------------------------------------------------------------ #

class CameraService(ABC):
    """Abstract camera interface — BGR frames as numpy arrays."""

    @abstractmethod
    def open(self) -> None:
        """Initialize and start the camera."""

    @abstractmethod
    def read_frame(self) -> Optional[np.ndarray]:
        """Return the latest BGR frame, or None on failure."""

    @abstractmethod
    def close(self) -> None:
        """Release camera resources."""

    @property
    @abstractmethod
    def is_open(self) -> bool:
        """True if the camera is currently active."""

    def __enter__(self) -> "CameraService":
        self.open()
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


# ------------------------------------------------------------------ #
# OpenCV implementation (Ubuntu / desktop)
# ------------------------------------------------------------------ #

class OpenCVCameraService(CameraService):
    """OpenCV-based camera — works on Ubuntu and most Linux systems."""

    def __init__(self, device_index: int = 0, resolution: Tuple[int, int] = (640, 480)) -> None:
        self._device_index = device_index
        self._resolution = resolution
        self._cap = None

    def open(self) -> None:
        import cv2

        self._cap = cv2.VideoCapture(self._device_index)
        if not self._cap.isOpened():
            raise RuntimeError(f"Cannot open camera at index {self._device_index}")
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._resolution[0])
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._resolution[1])
        logger.info(f"OpenCVCameraService opened — device={self._device_index}, res={self._resolution}")

    def read_frame(self) -> Optional[np.ndarray]:
        if self._cap is None or not self._cap.isOpened():
            return None
        ret, frame = self._cap.read()
        return frame if ret else None

    def close(self) -> None:
        if self._cap:
            self._cap.release()
            self._cap = None
            logger.info("OpenCVCameraService closed")

    @property
    def is_open(self) -> bool:
        return self._cap is not None and self._cap.isOpened()


# ------------------------------------------------------------------ #
# PiCamera2 implementation (Raspberry Pi)
# ------------------------------------------------------------------ #

class PiCameraService(CameraService):
    """Picamera2-based camera for Raspberry Pi CSI module."""

    def __init__(self, resolution: Tuple[int, int] = (640, 480)) -> None:
        self._resolution = resolution
        self._camera = None
        self._opened = False

    def open(self) -> None:
        from picamera2 import Picamera2  # type: ignore[import]

        self._camera = Picamera2()
        config = self._camera.create_preview_configuration(
            main={"size": self._resolution, "format": "BGR888"}
        )
        self._camera.configure(config)
        self._camera.start()
        self._opened = True
        logger.info(f"PiCameraService opened — res={self._resolution}")

    def read_frame(self) -> Optional[np.ndarray]:
        if not self._opened or self._camera is None:
            return None
        return self._camera.capture_array()

    def close(self) -> None:
        if self._camera and self._opened:
            self._camera.stop()
            self._camera.close()
            self._opened = False
            logger.info("PiCameraService closed")

    @property
    def is_open(self) -> bool:
        return self._opened


# ------------------------------------------------------------------ #
# Factory
# ------------------------------------------------------------------ #

def _find_camera_index(resolution: Tuple[int, int]) -> int:
    """Scan /dev/video0-9 and return the first index that OpenCV can open."""
    import cv2

    for idx in range(10):
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            ret, _ = cap.read()
            cap.release()
            if ret:
                logger.info(f"Auto-detected camera at index {idx}")
                return idx
        else:
            cap.release()
    raise RuntimeError("No camera device found (indices 0-9 all failed)")


def create_camera_service(
    device_index: int | None = None,
    resolution: Tuple[int, int] = (640, 480),
) -> CameraService:
    """Return the best available CameraService for the current platform.

    On Raspberry Pi: tries PiCameraService first, falls back to OpenCV.
    Elsewhere: auto-scans indices 0-9 for the first working camera.

    Args:
        device_index: OpenCV device index. None = auto-detect.
        resolution: (width, height) tuple.

    Returns:
        A CameraService instance (not yet opened).
    """
    if is_raspberry_pi():
        try:
            import picamera2  # type: ignore[import]  # noqa: F401
            logger.info("Raspberry Pi detected — using PiCameraService")
            return PiCameraService(resolution=resolution)
        except ImportError:
            logger.warning("picamera2 not available on Pi — falling back to OpenCV")

    if device_index is None:
        device_index = _find_camera_index(resolution)

    logger.info(f"Using OpenCVCameraService at index {device_index}")
    return OpenCVCameraService(device_index=device_index, resolution=resolution)
