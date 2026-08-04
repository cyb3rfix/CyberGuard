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
                    embeddings = self._detector.get_embeddings(frame)
                    if embeddings:
                        name, sim = self._recognizer.match(
                            embeddings[0], self._database.all()
                        )
                        if name is not None:
                            self.face_recognised.emit(name, sim)
                        else:
                            self.face_unknown.emit()

                elif self._mode == self.MODE_REGISTER:
                    if self._capture_requested.is_set():
                        self._capture_requested.clear()
                        embeddings = self._detector.get_embeddings(frame)
                        if embeddings:
                            self.embedding_ready.emit(embeddings[0])
                        else:
                            self.capture_failed.emit()

            except Exception as exc:
                self.error.emit(str(exc))
                self.msleep(100)
