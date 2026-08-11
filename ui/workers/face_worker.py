"""FaceWorker — persistent QThread for camera preview + face recognition/registration."""

from __future__ import annotations

import threading

from PySide6.QtCore import QThread, Signal

from utils.logger import logger


class FaceWorker(QThread):
    """Continuously grabs frames, runs detection, and either recognises or captures.

    Two modes:
        MODE_LOGIN:    Emit face_recognised / face_unknown on each frame.
        MODE_REGISTER: Emit embedding_ready only when request_capture() is called.

    Frame preview (frame_ready) is emitted in both modes.

    Signals:
        frame_ready(object):        BGR np.ndarray — update camera preview.
        face_recognised(str, float): name + similarity when a known face is seen.
        face_unknown():              Face detected but not in database.
        embedding_ready(object):     np.ndarray(512,) — response to request_capture().
        capture_failed():            request_capture() fired but no face was found.
        error(str):                  Unexpected exception in run loop.
    """

    frame_ready = Signal(object)
    face_recognised = Signal(str, float)
    face_unknown = Signal()
    embedding_ready = Signal(object)
    capture_failed = Signal()
    error = Signal(str)

    MODE_LOGIN = "login"
    MODE_REGISTER = "register"

    # Cadence controls — chosen to stop the InsightFace inference loop from
    # pegging the Pi 5 (was ~300% CPU, causing the power bank to brown out
    # the display during the login search).
    #
    # Preview stays smooth: every loop iteration still emits frame_ready.
    # Detection stride: only run the CNN every Nth frame (still ~2-3 Hz,
    # which is more than enough — the user just holds their face still).
    _LOGIN_INFERENCE_STRIDE = 3
    _LOGIN_LOOP_INTERVAL_MS = 100  # cap loop to ~10 fps preview

    def __init__(self, camera, detector, recognizer, database, parent=None) -> None:
        super().__init__(parent)
        self._camera = camera
        self._detector = detector
        self._recognizer = recognizer
        self._database = database
        self._mode = self.MODE_LOGIN
        self._capture_requested = threading.Event()
        self._running = True
        self._active = False  # camera open + frame processing enabled
        self._frame_counter = 0

    # ------------------------------------------------------------------ #
    # Control API (safe to call from any thread)
    # ------------------------------------------------------------------ #

    def set_mode(self, mode: str) -> None:
        self._mode = mode

    def resume(self) -> None:
        """Open the camera and enable frame processing (call from GUI thread)."""
        if not self._camera.is_open:
            self._camera.open()
        self._active = True
        logger.debug("FaceWorker: camera resumed")

    def suspend(self) -> None:
        """Disable frame processing and close the camera (call from GUI thread)."""
        self._active = False
        if self._camera.is_open:
            self._camera.close()
        logger.debug("FaceWorker: camera suspended")

    def request_capture(self) -> None:
        """Signal the worker to capture the next available embedding."""
        self._capture_requested.set()

    def save_face(self, name: str, embeddings: list) -> None:
        """Average a list of embeddings and persist to the face database."""
        from core.face.face_recognizer import FaceRecognizer

        avg = FaceRecognizer.average_embeddings(embeddings)
        self._database.add(name, avg)

    def stop(self) -> None:
        self._running = False

    # ------------------------------------------------------------------ #
    # QThread entry point
    # ------------------------------------------------------------------ #

    def run(self) -> None:
        while self._running:
            try:
                if not self._active:
                    self.msleep(50)
                    continue

                frame = self._camera.read_frame()
                if frame is None:
                    self.msleep(30)
                    continue

                self.frame_ready.emit(frame)

                if self._mode == self.MODE_LOGIN:
                    self._frame_counter += 1
                    # Skip inference on most frames — running InsightFace
                    # at full frame rate saturated all 4 cores and caused
                    # power-bank brownouts.
                    if self._frame_counter % self._LOGIN_INFERENCE_STRIDE == 0:
                        embeddings = self._detector.get_embeddings(frame)
                        if embeddings:
                            name, sim = self._recognizer.match(
                                embeddings[0], self._database.all()
                            )
                            if name is not None:
                                self.face_recognised.emit(name, sim)
                            else:
                                self.face_unknown.emit()
                    # Cap loop rate — keeps CPU headroom even when inference
                    # runs, and gives the ONNX threads room to breathe.
                    self.msleep(self._LOGIN_LOOP_INTERVAL_MS)

                elif self._mode == self.MODE_REGISTER:
                    if self._capture_requested.is_set():
                        self._capture_requested.clear()
                        embeddings = self._detector.get_embeddings(frame)
                        if embeddings:
                            self.embedding_ready.emit(embeddings[0])
                        else:
                            self.capture_failed.emit()
                    self.msleep(self._LOGIN_LOOP_INTERVAL_MS)

            except Exception as exc:
                self.error.emit(str(exc))
                self.msleep(100)
