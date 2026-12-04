import cv2
import numpy as np
import logging
import os
import threading
import time
from typing import Dict, Optional

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class CameraManager:
    def __init__(self):
        self.capture = None
        self.frame_thread = None
        self.latest_frame = None
        self.thread_running = False
        self.lock = threading.Lock()
        self.current_source = None
        self.source_type = "local"

    @staticmethod
    def _camera_index() -> int:
        try:
            return int(os.getenv("CAMERA_INDEX", "0"))
        except ValueError:
            logger.warning("CAMERA_INDEX inválido; usando 0")
            return 0

    def initialize(self, auto_connect: bool = True) -> bool:
        if not auto_connect:
            return False

        index = self._camera_index()
        logger.info(f"Conectando cámara local (CAMERA_INDEX={index})")

        if self.connect_local(index):
            logger.info("Cámara local inicializada.")
            return True

        logger.warning("No se detectó la cámara local.")
        return False

    def _start_reading_thread(self):
        if self.frame_thread is not None:
            self.thread_running = False
            self.frame_thread.join(timeout=1.0)

        self.thread_running = True
        self.frame_thread = threading.Thread(
            target=self._update_frame, daemon=True, name="CameraReadThread"
        )
        self.frame_thread.start()
        logger.info("Hilo de lectura de cámara iniciado.")

    def _update_frame(self):
        consecutive_errors = 0

        while self.thread_running and self.capture is not None:
            try:
                if not self.capture.isOpened():
                    time.sleep(0.1)
                    continue

                grabbed = self.capture.grab()

                if not grabbed:
                    consecutive_errors += 1
                    time.sleep(0.1)
                    continue

                ret, frame = self.capture.retrieve()

                if ret and frame is not None:
                    consecutive_errors = 0
                    with self.lock:
                        self.latest_frame = frame
                else:
                    consecutive_errors += 1
                    time.sleep(0.01)

            except Exception as e:
                consecutive_errors += 1
                logger.error(f"Error leyendo frame de cámara: {e}")
                time.sleep(0.1)

            if consecutive_errors > 50:
                logger.warning(
                    "Demasiados errores consecutivos leyendo la cámara; "
                    "se detiene el hilo de lectura."
                )
                self.thread_running = False
                break

    def connect_local(self, cam_index: int = 0) -> bool:
        self.close()

        # En Windows, DirectShow (CAP_DSHOW) evita fallos de MSMF (-1072875772)
        # con cámaras virtuales de celular (DroidCam, Iriun, Phone Link, etc.).
        backends = [cv2.CAP_DSHOW, cv2.CAP_ANY] if os.name == "nt" else [cv2.CAP_ANY]
        cap = None

        for backend in backends:
            candidate = cv2.VideoCapture(cam_index, backend)
            if candidate.isOpened():
                ret, frame = candidate.read()
                if ret and frame is not None:
                    cap = candidate
                    logger.info(
                        f"Cámara {cam_index} abierta correctamente (backend={backend}, shape={frame.shape})."
                    )
                    with self.lock:
                        self.latest_frame = frame
                    break
                candidate.release()

        if cap is None:
            logger.warning(f"No se pudo obtener video de la cámara local (índice={cam_index}).")
            return False

        self.capture = cap
        self.current_source = cam_index
        self.source_type = "local"
        self._start_reading_thread()
        return True

    def connect_url(self, stream_url: str) -> bool:
        """Conecta una cámara de celular o cámara IP por URL HTTP/MJPEG/RTSP."""
        url = (stream_url or "").strip()
        if not url:
            logger.warning("URL de cámara vacía.")
            return False

        self.close()
        logger.info(f"Conectando cámara por URL: {url}")
        cap = cv2.VideoCapture(url)
        if not cap.isOpened():
            logger.warning(f"No se pudo abrir el stream de cámara: {url}")
            cap.release()
            return False

        ret, frame = cap.read()
        if ret and frame is not None:
            with self.lock:
                self.latest_frame = frame

        self.capture = cap
        self.current_source = url
        self.source_type = "url"
        self._start_reading_thread()
        logger.info(f"Cámara por URL conectada correctamente: {url}")
        return True

    def get_frame(self) -> Optional[np.ndarray]:
        with self.lock:
            if self.latest_frame is not None:
                return self.latest_frame.copy()
        return None

    def get_status(self) -> Dict[str, object]:
        capture_open = bool(self.capture is not None and self.capture.isOpened())
        thread_alive = bool(
            self.frame_thread is not None and self.frame_thread.is_alive()
        )
        return {
            "connected": capture_open and self.thread_running and thread_alive,
            "source": self.current_source,
            "source_type": self.source_type,
        }

    def close(self):
        self.thread_running = False

        if self.frame_thread is not None:
            self.frame_thread.join(timeout=1.0)
            self.frame_thread = None

        if self.capture:
            self.capture.release()

        self.capture = None
        self.latest_frame = None
        logger.info("Cámara cerrada y hilo detenido.")
