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
        cap = cv2.VideoCapture(cam_index)
        if not cap.isOpened():
            logger.warning("No se pudo abrir la cámara local.")
            cap.release()
            return False

        self.capture = cap

        self._start_reading_thread()

        return True

    def get_frame(self) -> Optional[np.ndarray]:
        with self.lock:
            if self.latest_frame is not None:
                return self.latest_frame.copy()
        return None

    def get_status(self) -> Dict[str, bool]:
        capture_open = bool(self.capture is not None and self.capture.isOpened())
        thread_alive = bool(
            self.frame_thread is not None and self.frame_thread.is_alive()
        )
        return {
            "connected": capture_open and self.thread_running and thread_alive,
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
