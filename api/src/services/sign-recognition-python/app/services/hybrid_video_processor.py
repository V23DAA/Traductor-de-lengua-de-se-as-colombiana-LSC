import time
import logging
import cv2
import numpy as np
from collections import deque
from typing import Tuple, Dict, Any, Optional

from app.services.camera_manager import CameraManager
from app.services.holistic_processor import HolisticProcessor
from app.services.prediction_smoother import PredictionSmoother
from app.models.hybrid_sign_classifier import HybridSignClassifier
from app.models.letter_biomech_classifier import LetterBiomechClassifier
from app.utils.performance_monitor import PerformanceMonitor

logger = logging.getLogger(__name__)


class HybridVideoProcessor:
    def __init__(
        self,
        camera_manager: CameraManager,
        classifier: HybridSignClassifier,
        holistic_processor: HolisticProcessor,
        show_video: bool = False,
        smoothing_window: int = 7
    ):
        self.camera_manager = camera_manager
        self.classifier = classifier
        self.letter_classifier = LetterBiomechClassifier()
        self.holistic_processor = holistic_processor
        self.show_video = show_video
        self.smoother = PredictionSmoother(smoothing_window)
        self.performance = PerformanceMonitor()
        self.current_prediction = ("", 0.0)
        self.last_inference_time = 0.0

        self.sequence_buffer = deque(maxlen=30)
        self.initialized = False
        self.no_detection_counter = 0
        self.stability_threshold = 5
        self.confidence_threshold = 0.4

        self.target_resolution = (640, 480)
        self.current_frame_size = None
        self.recognition_mode = "words"  # "words" (258 con pose) o "letters" (pose=0 como LSC_Signos_Data)

        logger.info("HybridVideoProcessor inicializado (OPTIMIZADO)")

    def initialize_camera(self, auto_connect: bool = True) -> bool:
        if not auto_connect:
            logger.info("Inicialización manual de cámara deshabilitada")
            return False

        ok = self.camera_manager.initialize(auto_connect=True)
        self.initialized = ok

        if ok:
            logger.info("Cámara inicializada correctamente")
        else:
            logger.warning("No se pudo inicializar ninguna cámara")

        return ok

    def get_camera_status(self) -> Dict[str, Any]:
        return self.camera_manager.get_status()

    def close(self):
        try:
            self.holistic_processor.close()
            self.camera_manager.close()
            if self.show_video:
                cv2.destroyAllWindows()
            logger.info("HybridVideoProcessor cerrado correctamente")
        except Exception as e:
            logger.error(f"Error cerrando HybridVideoProcessor: {e}")

    def process_next_frame(self) -> Optional[Tuple[np.ndarray, str, float]]:
        frame = self.camera_manager.get_frame()
        if frame is None:
            return None

        self.performance.start_frame()

        h, w = frame.shape[:2]
        max_w, max_h = self.target_resolution
        if w > max_w or h > max_h:
            scale = min(max_w / float(w), max_h / float(h))
            new_w = max(2, int(round(w * scale)))
            new_h = max(2, int(round(h * scale)))
            if self.current_frame_size != (w, h):
                logger.info(f"Ajustando resolución proporcional: {w}x{h} -> {new_w}x{new_h}")
                self.current_frame_size = (w, h)
            frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
            h, w = new_h, new_w
        aspect_ratio = float(w) / float(h) if h > 0 else 1.0

        landmarks_vector, results = self.holistic_processor.process(frame)
        has_hands = self.holistic_processor.has_hands(results)

        if not has_hands:
            self.no_detection_counter += 1

            if self.no_detection_counter > self.stability_threshold:
                if len(self.sequence_buffer) > 0:
                    self.sequence_buffer.clear()
                    self.smoother.reset()
                    logger.debug("Buffer limpiado por falta de detecciones")
                self.current_prediction = ("NO_HANDS_DETECTED", 0.0)

            annotated = self._annotate_minimal(frame, "Sin manos", results)
            self.performance.end_frame()
            return annotated, "NO_HANDS_DETECTED", 0.0

        self.no_detection_counter = 0

        if landmarks_vector is None or landmarks_vector.shape[0] != 258:
            logger.warning(f"Landmarks inválidos: {landmarks_vector.shape if landmarks_vector is not None else 'None'}")
            annotated = self._annotate_minimal(frame, "Error extracción", results)
            self.performance.end_frame()
            return annotated, "ERROR_EXTRACTION", 0.0

        if self.recognition_mode == "letters":
            # Las 27 letras de LSC_Signos_Data (126 features) se entrenaron con pose=0
            landmarks_vector = landmarks_vector.copy()
            landmarks_vector[:132] = 0.0

        self.sequence_buffer.append(landmarks_vector)

        min_frames = 10 if self.recognition_mode == "letters" else 30
        if len(self.sequence_buffer) < min_frames:
            frames_needed = min_frames - len(self.sequence_buffer)
            annotated = self._annotate_minimal(
                frame, 
                f"Cargando... ({frames_needed})", 
                results
            )
            self.performance.end_frame()
            return annotated, "LOADING_SEQUENCE", 0.0

        buf_list = list(self.sequence_buffer)
        if len(buf_list) < 30:
            # Rellenar al inicio para mantener forma uniforme (1, 30, 258) en Modo Letras
            pad = [buf_list[0]] * (30 - len(buf_list))
            buf_list = pad + buf_list

        sequence_array = np.array(buf_list, dtype=np.float32)
        sequence_array = sequence_array.reshape(1, 30, 258)

        start_inf = time.perf_counter()
        try:
            if self.recognition_mode == "letters":
                prediction, confidence = self.letter_classifier.predict(
                    sequence_array, aspect_ratio=aspect_ratio
                )
            else:
                prediction, confidence = self.classifier.predict(sequence_array)

            # Voto por mayoría: sin consenso entre las últimas inferencias no hay seña
            if not prediction.startswith("ERROR"):
                stable = self.smoother.update(prediction, confidence)
                prediction, confidence = stable or ("BAJA_CONFIANZA", 0.0)

            if confidence < self.confidence_threshold:
                original_pred = prediction
                prediction = "BAJA_CONFIANZA"
                logger.debug(f"Confianza baja: {original_pred} ({confidence:.2%})")

        except Exception as e:
            logger.error(f"Error en inferencia: {e}", exc_info=True)
            prediction, confidence = "ERROR_PREDICCION", 0.0

        self.last_inference_time = time.perf_counter() - start_inf
        self.current_prediction = (prediction, confidence)

        processed_frame = self._annotate_minimal(
            frame,
            prediction,
            results,
            confidence
        )

        self.performance.end_frame()

        if self.show_video:
            cv2.imshow("Hybrid Sign Recognition", processed_frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                logger.info("Tecla 'q' presionada, cerrando...")
                self.close()
            elif key == ord('r'):
                logger.info("Tecla 'r' presionada, reiniciando buffer...")
                self.reset_classifier()

        return processed_frame, prediction, confidence

    def _annotate_minimal(
        self,
        frame: np.ndarray,
        text: str,
        results,
        confidence: Optional[float] = None
    ) -> np.ndarray:

        annotated = frame

        h, w = annotated.shape[:2]

        try:
            # Dibujar pose y manos sobre el frame que se envía al frontend
            if results is not None:
                annotated = self.holistic_processor.draw_landmarks(annotated, results)

        except Exception as e:
            logger.error(f"Error dibujando landmarks: {e}")

        cv2.rectangle(annotated, (0, 0), (w, 50), (0, 0, 0), -1)

        mode_tag = "[LETRAS]" if self.recognition_mode == "letters" else "[PALABRAS]"
        display_text = f"{mode_tag} {text}"
        if confidence is not None and confidence > 0:
            display_text += f" {int(confidence*100)}%"
            
            color = (0, 255, 0) if confidence > 0.7 else (0, 255, 255) if confidence > 0.4 else (0, 165, 255)
        else:
            color = (255, 255, 255)

        cv2.putText(
            annotated, display_text, (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2, cv2.LINE_AA
        )

        buffer_text = f"{len(self.sequence_buffer)}/30"
        cv2.putText(
            annotated, buffer_text, (w - 80, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1, cv2.LINE_AA
        )

        return annotated

    def _annotate_frame(
        self,
        frame: np.ndarray,
        text: str,
        confidence: Optional[float] = None,
        show_buffer: bool = False,
        show_inference_time: bool = False
    ) -> np.ndarray:

        return self._annotate_minimal(frame, text, None, confidence)

    def reset_classifier(self):
        self.sequence_buffer.clear()
        self.smoother.reset()
        self.current_prediction = ("", 0.0)
        self.no_detection_counter = 0
        logger.info("Clasificador reiniciado (buffer limpiado)")

    def get_current_prediction(self) -> Tuple[str, float]:
        return self.current_prediction

    def set_confidence_threshold(self, threshold: float):
        if 0.0 <= threshold <= 1.0:
            self.confidence_threshold = threshold
            logger.info(f"Umbral de confianza ajustado a {threshold:.2%}")
        else:
            logger.warning(f"Umbral inválido: {threshold}")

    def set_recognition_mode(self, mode: str) -> str:
        normalized = "letters" if mode == "letters" else "words"
        if normalized != self.recognition_mode:
            self.recognition_mode = normalized
            self.reset_classifier()
            logger.info(f"Modo de reconocimiento cambiado a: {normalized}")
        return self.recognition_mode

    def get_stats(self) -> Dict[str, Any]:
        return {
            "buffer_size": len(self.sequence_buffer),
            "buffer_capacity": 30,
            "buffer_full": len(self.sequence_buffer) == 30,
            "current_prediction": self.current_prediction[0],
            "current_confidence": self.current_prediction[1],
            "last_inference_time_ms": self.last_inference_time * 1000,
            "fps": self.performance.get_fps(),
            "confidence_threshold": self.confidence_threshold,
            "smoothing_window": self.smoother.window_size,
            "no_detection_counter": self.no_detection_counter
        }