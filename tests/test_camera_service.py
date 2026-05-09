"""Tests for CameraService — hardware-independent (mocked OpenCV)."""

import numpy as np
import pytest
from unittest.mock import patch, MagicMock


# ------------------------------------------------------------------ #
# Import
# ------------------------------------------------------------------ #

def test_import():
    from services.camera_service import (
        CameraService,
        OpenCVCameraService,
        PiCameraService,
        create_camera_service,
    )
    assert CameraService is not None


# ------------------------------------------------------------------ #
# Factory — non-Pi platform
# ------------------------------------------------------------------ #

def test_factory_returns_opencv_on_desktop():
    from services.camera_service import create_camera_service, OpenCVCameraService
    with patch("utils.platform_utils._IS_PI", False):
        svc = create_camera_service()
    assert isinstance(svc, OpenCVCameraService)


def test_factory_returns_picamera_on_pi_when_available():
    from services.camera_service import create_camera_service, PiCameraService

    mock_picamera2 = MagicMock()
    with patch("utils.platform_utils._IS_PI", True), \
         patch.dict("sys.modules", {"picamera2": mock_picamera2}):
        svc = create_camera_service()
    assert isinstance(svc, PiCameraService)


def test_factory_falls_back_to_opencv_on_pi_without_picamera():
    from services.camera_service import create_camera_service, OpenCVCameraService

    with patch("utils.platform_utils._IS_PI", True), \
         patch("builtins.__import__", side_effect=lambda n, *a, **k: (_ for _ in ()).throw(ImportError()) if n == "picamera2" else __import__(n, *a, **k)):
        # Pass explicit device_index to skip auto-scan (which imports cv2 internally)
        svc = create_camera_service(device_index=0)
    assert isinstance(svc, OpenCVCameraService)


# ------------------------------------------------------------------ #
# OpenCVCameraService lifecycle
# ------------------------------------------------------------------ #

@pytest.fixture
def mock_cap():
    cap = MagicMock()
    cap.isOpened.return_value = True
    fake_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    cap.read.return_value = (True, fake_frame)
    return cap


def test_opencv_open_close(mock_cap):
    from services.camera_service import OpenCVCameraService

    with patch("cv2.VideoCapture", return_value=mock_cap):
        svc = OpenCVCameraService(device_index=0)
        assert not svc.is_open
        svc.open()
        assert svc.is_open
        svc.close()
        assert not svc.is_open


def test_opencv_read_frame_returns_ndarray(mock_cap):
    from services.camera_service import OpenCVCameraService

    with patch("cv2.VideoCapture", return_value=mock_cap):
        svc = OpenCVCameraService()
        svc.open()
        frame = svc.read_frame()

    assert isinstance(frame, np.ndarray)
    assert frame.shape == (480, 640, 3)


def test_opencv_read_frame_returns_none_when_closed():
    from services.camera_service import OpenCVCameraService

    svc = OpenCVCameraService()
    assert svc.read_frame() is None


def test_opencv_context_manager(mock_cap):
    from services.camera_service import OpenCVCameraService

    with patch("cv2.VideoCapture", return_value=mock_cap):
        with OpenCVCameraService() as svc:
            assert svc.is_open
        assert not svc.is_open


def test_opencv_open_fails_on_unavailable_device():
    from services.camera_service import OpenCVCameraService

    bad_cap = MagicMock()
    bad_cap.isOpened.return_value = False
    with patch("cv2.VideoCapture", return_value=bad_cap):
        svc = OpenCVCameraService(device_index=99)
        with pytest.raises(RuntimeError, match="Cannot open camera"):
            svc.open()


def test_opencv_read_returns_none_on_cap_fail(mock_cap):
    from services.camera_service import OpenCVCameraService

    mock_cap.read.return_value = (False, None)
    with patch("cv2.VideoCapture", return_value=mock_cap):
        svc = OpenCVCameraService()
        svc.open()
        frame = svc.read_frame()
    assert frame is None
