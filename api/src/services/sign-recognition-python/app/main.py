import base64
import json
import asyncio
import os
import httpx
import logging
import time
import threading
import cv2
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional

from dotenv import load_dotenv

from app.services.camera_manager import CameraManager
from app.services.holistic_processor import HolisticProcessor
from app.services.hybrid_video_processor import HybridVideoProcessor
from app.utils.performance_monitor import PerformanceMonitor
from app.models.hybrid_sign_classifier import HybridSignClassifier

# Cargar configuracion desde .env (si existe)
load_dotenv()

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("HYBRID_ASL_APP")

# Configuracion API nodejs (Hito 2 usara esta URL para sesiones/traducciones)
API_URL = os.getenv("NODE_API_URL", "http://192.168.56.1:3000").rstrip("/")

# Umbral unico de confianza (evita los dos umbrales distintos de antes)
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))

# Inferencias que votan para estabilizar la prediccion (1 = sin suavizado)
SMOOTHING_WINDOW = int(os.getenv("SMOOTHING_WINDOW", "7"))

# Etiquetas internas que nunca deben enviarse como traduccion
INVALID_PREDICTIONS = {"NO_HANDS_DETECTED", "LOADING_SEQUENCE", "BAJA_CONFIANZA"}

# Cliente http para comunicacion con Nodejs
http_client = httpx.AsyncClient(timeout=5.0)

app = FastAPI(
    title="Hybrid Sign Language Recognition API",
    description="API para reconocimiento de lenguaje de señas colombiano (LSC)",
    version="2.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Integracion con Node.js
async def notify_translation_to_nodejs(
    session_id: int, text_output: str, confidence: float
):
    """
    Notifica una traducción al backend Node.js para:
    1. Guardar en PostgreSQL
    2. Mostrar en el ESP32 LCD
    3. Notificar al frontend vía Socket.IO

    Si Node no responde, solo se registra el fallo: el servicio sigue funcionando.
    """
    try:
        response = await http_client.post(
            f"{API_URL}/api/translations",
            json={
                "sessionId": session_id,
                "textOutput": text_output,
                "confidence": confidence,
            },
        )

        if response.status_code == 200:
            logger.info(f"Traducción enviada a Node.js: {text_output}")
            return response.json()
        else:
            logger.warning(f"Error enviando traducción: {response.status_code}")
            return None

    except Exception as e:
        logger.error(f"Error comunicando con Node.js: {e}")
        return None


async def get_calibration_from_nodejs():
    """
    Obtiene la calibración actual desde el backend Node.js.
    """
    try:
        response = await http_client.get(f"{API_URL}/api/calibration")

        if response.status_code == 200:
            data = response.json()
            calibration = data.get("calibration")
            logger.info(f"Calibración obtenida: {calibration}")
            return calibration
        else:
            logger.warning("No se pudo obtener calibración")
            return None

    except Exception as e:
        logger.error(f"Error obteniendo calibración: {e}")
        return None


async def apply_calibration_from_nodejs():
    """
    Aplica al arrancar el confidenceThreshold de GET /api/calibration.
    Si Node no está disponible, se mantiene el valor de .env.
    """
    global CONFIDENCE_THRESHOLD

    try:
        calibration = await asyncio.wait_for(
            get_calibration_from_nodejs(), timeout=2.0
        )
    except asyncio.TimeoutError:
        logger.warning(
            "Node.js no respondió a tiempo; se usa CONFIDENCE_THRESHOLD de .env"
        )
        return

    if not calibration:
        return

    try:
        threshold = float(calibration.get("confidenceThreshold"))
    except (TypeError, ValueError):
        logger.warning(
            f"confidenceThreshold inválido en calibración: {calibration}"
        )
        return

    if 0.0 <= threshold <= 1.0:
        CONFIDENCE_THRESHOLD = threshold
        video_processor.set_confidence_threshold(threshold)
        logger.info(f"Umbral de confianza aplicado desde Node: {threshold}")
    else:
        logger.warning(f"confidenceThreshold fuera de rango: {threshold}")


async def create_session_in_nodejs() -> Optional[int]:
    """
    Crea una sesión en Node.js (POST /api/sessions).
    Devuelve el sessionId o None si Node no está disponible.
    """
    try:
        response = await http_client.post(f"{API_URL}/api/sessions")

        if response.is_success:
            data = response.json()
            session_id = data.get("sessionId")
            if data.get("success") and session_id is not None:
                logger.info(f"Sesión creada en Node.js: {session_id}")
                return session_id

        logger.warning(
            f"No se pudo crear la sesión en Node.js: {response.status_code} "
            f"{response.text[:200]}"
        )
        return None

    except Exception as e:
        logger.error(f"Error creando sesión en Node.js: {e}")
        return None


async def end_session_in_nodejs(session_id: int) -> bool:
    """
    Finaliza una sesión en Node.js (POST /api/sessions/{id}/end).
    """
    try:
        response = await http_client.post(
            f"{API_URL}/api/sessions/{session_id}/end"
        )

        if response.is_success:
            logger.info(f"Sesión finalizada en Node.js: {session_id}")
            return True

        logger.warning(
            f"No se pudo finalizar la sesión en Node.js: "
            f"{response.status_code} {response.text[:200]}"
        )
        return False

    except Exception as e:
        logger.error(f"Error finalizando sesión en Node.js: {e}")
        return False



class SharedState:
    def __init__(self):
        self.lock = threading.Lock()
        self.latest_message = None
        self.is_running = False
        self.current_session_id = None

    def update(self, message_dict):
        with self.lock:
            self.latest_message = message_dict

    def get_latest(self):
        with self.lock:
            return self.latest_message.copy() if self.latest_message else None

    def set_running(self, running: bool):
        with self.lock:
            self.is_running = running

    def is_active(self):
        with self.lock:
            return self.is_running

    def set_current_session(self, session_id: Optional[int]):
        with self.lock:
            self.current_session_id = session_id

    def get_current_session(self) -> Optional[int]:
        with self.lock:
            return self.current_session_id


shared_state = SharedState()
camera_manager = CameraManager()

holistic_processor = HolisticProcessor(
    detection_conf=0.4, tracking_conf=0.4, model_complexity=1
)

# Clasificador Híbrido
classifier = HybridSignClassifier(
    model_path="trained_models/NewModel/best_hybrid_model.keras",
    vocab_path="trained_models/NewModel/hybrid_vocabulary.json",
    scaler_path="trained_models/NewModel/hybrid_scaler.save",
)

# Video Processor
video_processor = HybridVideoProcessor(
    camera_manager=camera_manager,
    classifier=classifier,
    holistic_processor=holistic_processor,
    show_video=False,
    smoothing_window=SMOOTHING_WINDOW,
)
video_processor.set_confidence_threshold(CONFIDENCE_THRESHOLD)

# Performance Monitor
performance_monitor = PerformanceMonitor()

# Clientes conectados
connected_video_clients = set()
connected_control_clients = set()

# Event loop principal, usado para enviar corrutinas desde el hilo de video
main_event_loop: Optional[asyncio.AbstractEventLoop] = None


def _log_async_result(future):
    try:
        future.result()
    except Exception as e:
        logger.error(f"Error en tarea asíncrona: {e}")


def video_processing_loop():
    logger.info("Thread de procesamiento de video iniciado")

    fps_counter = 0
    fps_start = time.time()

    last_prediction = None
    last_prediction_time = 0
    prediction_cooldown = 2.0

    # Uso de CPU y RAM del equipo; se refresca una vez por segundo
    system_usage = {}

    while shared_state.is_active():
        try:
            result = video_processor.process_next_frame()

            if result is not None:
                frame, prediction, confidence = result

                fps_counter += 1
                if time.time() - fps_start >= 1.0:
                    processing_fps = fps_counter
                    fps_counter = 0
                    fps_start = time.time()
                    # psutil compara contra su llamada anterior: medir en cada
                    # frame daria valores inestables
                    system_usage = (
                        video_processor.performance.get_system_usage() or {}
                    )
                else:
                    processing_fps = video_processor.performance.get_fps()

                try:
                    _, buffer = cv2.imencode(
                        ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 60]
                    )
                    frame_base64 = base64.b64encode(buffer).decode("utf-8")
                    frame_uri = f"data:image/jpeg;base64,{frame_base64}"
                except Exception as e:
                    logger.error(f"Error codificando frame: {e}")
                    frame_uri = None

                if frame_uri:
                    stats = {
                        "type": "video_frame",
                        "frame": frame_uri,
                        "prediction": prediction,
                        "confidence": float(confidence),
                        "performance": {
                            "fps": processing_fps,
                            "inference_time_ms": video_processor.last_inference_time
                            * 1000,
                            "cpu": system_usage.get("cpu_percent", 0.0),
                            "ram": system_usage.get("ram_percent", 0.0),
                        },
                        "buffer_status": {
                            "current": len(video_processor.sequence_buffer),
                            "max": 30,
                        },
                        "camera_info": camera_manager.get_status(),
                    }
                    shared_state.update(stats)

                current_time = time.time()

                is_valid_prediction = (
                    confidence >= CONFIDENCE_THRESHOLD
                    and prediction not in INVALID_PREDICTIONS
                    and not prediction.startswith("ERROR")
                )

                if is_valid_prediction:
                    current_session_id = shared_state.get_current_session()

                    # Una seña -> una traducción. Se vuelve a enviar la misma
                    # etiqueta solo si cambió o si hubo un reset por no manos.
                    if (
                        current_session_id
                        and main_event_loop is not None
                        and prediction != last_prediction
                        and current_time - last_prediction_time
                        >= prediction_cooldown
                    ):
                        future = asyncio.run_coroutine_threadsafe(
                            notify_translation_to_nodejs(
                                session_id=current_session_id,
                                text_output=prediction,
                                confidence=confidence,
                            ),
                            main_event_loop,
                        )
                        future.add_done_callback(_log_async_result)

                        last_prediction = prediction
                        last_prediction_time = current_time

                        logger.info(
                            f"Traducción enviada: {prediction} ({confidence:.2f})"
                        )
                elif prediction == "NO_HANDS_DETECTED":
                    # Permite reconocer de nuevo la misma seña posteriormente.
                    last_prediction = None

            else:
                time.sleep(0.01)

        except Exception as e:
            logger.error(f"Error en loop de procesamiento: {e}", exc_info=True)
            time.sleep(0.1)
    logger.info("Thread de procesamiento de video detenido")


processing_thread: Optional[threading.Thread] = None


@app.on_event("startup")
async def startup_event():
    global processing_thread, main_event_loop

    main_event_loop = asyncio.get_running_loop()

    logger.info("=" * 70)
    logger.info("INICIANDO HYBRID SIGN LANGUAGE RECOGNITION API")
    logger.info("=" * 70)

    # Aplicar calibración de Node si está disponible (sin bloquear el arranque)
    await apply_calibration_from_nodejs()

    logger.info(
        f"Configuración: NODE_API_URL={API_URL}, "
        f"CONFIDENCE_THRESHOLD={CONFIDENCE_THRESHOLD}, "
        f"SMOOTHING_WINDOW={SMOOTHING_WINDOW}"
    )

    # Inicializar cámara (local o ESP32 según .env). Nunca bloquea el arranque.
    logger.info("Inicializando cámara...")
    try:
        camera_manager.initialize(auto_connect=True)
        if camera_manager.get_status()["connected"]:
            logger.info("Cámara inicializada correctamente")
        else:
            logger.warning(
                "No se pudo iniciar ninguna cámara; el servicio seguirá disponible"
            )
    except Exception as e:
        logger.error(f"Error inicializando cámara: {e}")

    # Iniciar thread de procesamiento de video
    logger.info("Iniciando thread de procesamiento de video...")
    shared_state.set_running(True)
    processing_thread = threading.Thread(
        target=video_processing_loop, daemon=True, name="VideoProcessingThread"
    )
    processing_thread.start()
    logger.info("Thread de procesamiento iniciado")

    logger.info("=" * 70)
    logger.info("API LISTA PARA RECIBIR CONEXIONES")
    logger.info("=" * 70)


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Cerrando aplicación...")
    # Primero detener video/cámara, después cerrar el cliente HTTP
    shared_state.set_running(False)
    if processing_thread:
        processing_thread.join(timeout=5)
        logger.info("Thread de procesamiento de video detenido")
    video_processor.close()
    await http_client.aclose()
    logger.info("Recursos liberados")


@app.websocket("/ws/video")
async def websocket_video(websocket: WebSocket):
    await websocket.accept()
    connected_video_clients.add(websocket)
    client_id = id(websocket)
    logger.info(f"Cliente {client_id} conectado al stream de video")

    try:
        # Estado inicial para que el frontend conozca cámara y modelo
        await websocket.send_json(
            {
                "type": "init",
                "camera_status": camera_manager.get_status(),
                "recognition_mode": video_processor.recognition_mode,
                "model_info": {
                    "type": "hybrid",
                    "features": 258,
                    "classes": len(classifier.classes),
                },
            }
        )

        while True:
            message = shared_state.get_latest()

            if message is not None:
                await websocket.send_text(json.dumps(message))

            await asyncio.sleep(0.033)

    except WebSocketDisconnect:
        connected_video_clients.discard(websocket)
        logger.info(f"Cliente {client_id} desconectado del stream")
    except Exception as e:
        connected_video_clients.discard(websocket)
        logger.error(f"Error en WS video: {e}")


@app.websocket("/ws/control")
async def websocket_control(websocket: WebSocket):

    await websocket.accept()
    connected_control_clients.add(websocket)
    client_id = id(websocket)
    logger.info(f"Cliente {client_id} conectado al canal de control")

    try:
        while True:
            message = await websocket.receive_text()
            data = json.loads(message)
            command = data.get("command")

            if command == "get_status":
                await websocket.send_json(
                    {
                        "type": "system_status",
                        "camera_status": camera_manager.get_status(),
                        "recognition_mode": video_processor.recognition_mode,
                        "fps": performance_monitor.get_fps(),
                        "model_info": {
                            "type": "hybrid",
                            "features": 258,
                            "classes": len(classifier.classes),
                        },
                        "connected_clients": {
                            "video": len(connected_video_clients),
                            "control": len(connected_control_clients),
                        },
                    }
                )

            elif command == "change_camera":
                source_type = data.get("source_type", "local")
                try:
                    if source_type == "url":
                        url = str(data.get("url", "")).strip()
                        ok = await asyncio.to_thread(camera_manager.connect_url, url)
                    else:
                        cam_index = int(data.get("index", 0))
                        ok = await asyncio.to_thread(
                            camera_manager.connect_local, cam_index
                        )
                    video_processor.reset_classifier()
                    await websocket.send_json(
                        {
                            "type": "camera_status",
                            "success": ok,
                            "camera_status": camera_manager.get_status(),
                        }
                    )
                except Exception as e:
                    logger.error(f"Error cambiando cámara: {e}")
                    await websocket.send_json(
                        {
                            "type": "camera_status",
                            "success": False,
                            "camera_status": camera_manager.get_status(),
                            "message": str(e),
                        }
                    )

            elif command == "set_mode":
                mode = video_processor.set_recognition_mode(str(data.get("mode", "words")))
                await websocket.send_json(
                    {
                        "type": "recognition_mode",
                        "mode": mode,
                        "message": (
                            "Modo Letras (A–Z) activado"
                            if mode == "letters"
                            else "Modo Palabras LSC activado"
                        ),
                    }
                )

            elif command == "reset_classifier":
                try:
                    video_processor.reset_classifier()
                    await websocket.send_json(
                        {
                            "type": "info",
                            "message": "Clasificador reiniciado correctamente",
                        }
                    )
                    logger.info("Clasificador reiniciado por comando")
                except Exception as e:
                    logger.error(f"Error reiniciando clasificador: {e}")
                    await websocket.send_json(
                        {"type": "error", "message": f"Error: {str(e)}"}
                    )

            elif command == "start_session":
                try:
                    session_id = await create_session_in_nodejs()
                    if session_id is None:
                        await websocket.send_json(
                            {
                                "type": "error",
                                "message": (
                                    "No se pudo crear la sesión: "
                                    "Node.js no está disponible"
                                ),
                            }
                        )
                    else:
                        shared_state.set_current_session(session_id)
                        await websocket.send_json(
                            {"type": "session_started", "session_id": session_id}
                        )
                        logger.info(f"Sesión iniciada: {session_id}")
                except Exception as e:
                    logger.error(f"Error creando sesión: {e}")
                    await websocket.send_json(
                        {"type": "error", "message": "Error creando sesión"}
                    )

            elif command == "stop_session":
                session_id = data.get("session_id")
                if session_id is None:
                    session_id = shared_state.get_current_session()

                try:
                    ended = await end_session_in_nodejs(session_id) if session_id else True
                except Exception as e:
                    logger.error(f"Error finalizando sesión: {e}")
                    ended = False

                shared_state.set_current_session(None)

                if ended:
                    await websocket.send_json(
                        {"type": "session_ended", "session_id": session_id}
                    )
                else:
                    await websocket.send_json(
                        {
                            "type": "error",
                            "message": (
                                "No se pudo finalizar la sesión en Node.js; "
                                "se detuvo el envío local de traducciones"
                            ),
                        }
                    )


            else:
                await websocket.send_json(
                    {"type": "error", "message": f"Comando desconocido: {command}"}
                )

    except WebSocketDisconnect:
        connected_control_clients.discard(websocket)
        logger.info(f"Cliente {client_id} desconectado del control")
    except Exception as e:
        connected_control_clients.discard(websocket)
        logger.error(f"Error en WS control (cliente {client_id}): {e}")


@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "service": "Hybrid Sign Language Recognition",
        "version": "2.0.0",
        "connected_clients": {
            "video": len(connected_video_clients),
            "control": len(connected_control_clients),
        },
        "camera": camera_manager.get_status(),
        "recognition_mode": video_processor.recognition_mode,
        "model": {
            "type": "hybrid",
            "features": 258,
            "classes": len(classifier.classes),
        },
        "confidence_threshold": CONFIDENCE_THRESHOLD,
        "smoothing_window": SMOOTHING_WINDOW,
    }


@app.get("/api/vocabulary")
async def get_vocabulary():
    return {"vocabulary": classifier.classes, "total_classes": len(classifier.classes)}


@app.post("/api/sessions/start")
async def start_session():
    session_id = await create_session_in_nodejs()
    if session_id is None:
        raise HTTPException(
            status_code=503,
            detail="No se pudo crear la sesión: Node.js no está disponible",
        )

    shared_state.set_current_session(session_id)
    return {
        "session_id": session_id,
        "status": "started",
        "message": "Sesión iniciada correctamente",
    }


@app.post("/api/sessions/end/{session_id}")
async def end_session(session_id: int):
    ended = await end_session_in_nodejs(session_id)
    shared_state.set_current_session(None)

    if not ended:
        raise HTTPException(
            status_code=503,
            detail=(
                "No se pudo finalizar la sesión en Node.js; "
                "se detuvo el envío local de traducciones"
            ),
        )

    return {
        "status": "ended",
        "message": f"Sesión {session_id} finalizada correctamente",
    }
