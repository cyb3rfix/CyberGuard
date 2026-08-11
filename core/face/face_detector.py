"""Face detection using InsightFace buffalo_sc model."""

from __future__ import annotations

from typing import List, Optional, Tuple

import numpy as np

from config import settings
from utils.logger import logger


class FaceDetector:
    """Wraps InsightFace FaceAnalysis for detection and embedding extraction.

    Uses the lightweight buffalo_sc model (~16 MB) that runs on CPU via ONNX.
    Call prepare() before any inference — it is separate from __init__ so the
    constructor is cheap and safe to call without the model files present.
    """

    def __init__(
        self,
        model_name: str = settings.FACE_MODEL_NAME,
        model_root: str = str(settings.FACE_MODEL_DIR),
        det_size: Tuple[int, int] = (320, 320),
    ) -> None:
        self._model_name = model_name
        self._model_root = model_root
        self._det_size = det_size
        self._app = None

    # ------------------------------------------------------------------ #
    # Lifecycle
    # ------------------------------------------------------------------ #

    def prepare(self) -> None:
        """Load the InsightFace model. Downloads on first run (~16 MB).

        Caps CPU threads before ONNX Runtime is imported so face inference
        doesn't peg all 4 cores — that peak current draw sags the Pi's
        power rail and browns out the display during the login search.
        """
        import os

        # Must be set BEFORE onnxruntime / numpy BLAS import their thread pools.
        for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                  "NUMEXPR_NUM_THREADS", "ONNXRUNTIME_INTRA_OP_NUM_THREADS"):
            os.environ.setdefault(k, "2")

        import insightface
        from insightface.app import FaceAnalysis

        logger.info(f"Loading InsightFace model '{self._model_name}' from {self._model_root}")
        self._app = FaceAnalysis(
            name=self._model_name,
            root=self._model_root,
            allowed_modules=["detection", "recognition"],
        )
        self._app.prepare(ctx_id=-1, det_size=self._det_size)

        # Tell each ONNX session directly (env var is not always honoured by
        # sessions that were built before we could set it).
        try:
            for model in self._app.models.values():
                sess = getattr(model, "session", None)
                if sess is not None:
                    sess.set_providers(
                        sess.get_providers(),
                        [{"intra_op_num_threads": 2} for _ in sess.get_providers()],
                    )
        except Exception as exc:
            logger.debug(f"Could not override ONNX intra-op threads: {exc}")

        logger.info("InsightFace model ready (2 CPU threads)")

    @property
    def is_ready(self) -> bool:
        return self._app is not None

    # ------------------------------------------------------------------ #
    # Inference
    # ------------------------------------------------------------------ #

    def detect(self, frame: np.ndarray) -> list:
        """Run face detection + embedding on a BGR frame.

        Args:
            frame: BGR numpy array (H, W, 3).

        Returns:
            List of insightface Face objects, each with .bbox and .embedding.
            Empty list if no faces found or model not prepared.
        """
        if self._app is None:
            logger.warning("FaceDetector.detect called before prepare()")
            return []

        if frame is None or frame.size == 0:
            return []

        faces = self._app.get(frame)
        logger.debug(f"Detected {len(faces)} face(s)")
        return faces

    def get_largest_face(self, frame: np.ndarray) -> Optional[object]:
        """Return the face with the largest bounding-box area, or None.

        Args:
            frame: BGR numpy array.
        """
        faces = self.detect(frame)
        if not faces:
            return None

        def bbox_area(face: object) -> float:
            x1, y1, x2, y2 = face.bbox
            return max(0.0, (x2 - x1) * (y2 - y1))

        return max(faces, key=bbox_area)

    def get_embeddings(self, frame: np.ndarray) -> List[np.ndarray]:
        """Extract normalised 512-D embeddings for all detected faces.

        Args:
            frame: BGR numpy array.

        Returns:
            List of float32 arrays shape (512,).
        """
        faces = self.detect(frame)
        embeddings = []
        for face in faces:
            if face.embedding is not None:
                emb = face.embedding.astype(np.float32)
                norm = np.linalg.norm(emb)
                if norm > 0:
                    emb = emb / norm
                embeddings.append(emb)
        return embeddings
