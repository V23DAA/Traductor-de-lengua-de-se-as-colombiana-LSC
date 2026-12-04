"""
================================================================================
RECOLECTOR Y GENERADOR DE DATASET PROPIO - LENGUA DE SEÑAS COLOMBIANA (LSC)
Proyecto: Reconocimiento de LSC mediante Redes Neuronales (Conv1D + Bi-LSTM)
Asignatura: Redes Neuronales - UFPSO
================================================================================
Este programa resuelve el requerimiento de creación de un dataset propio
compatible con la arquitectura HybridColombianSignTrainer (30 frames x 258/126
features en archivos .npy extraídos con MediaPipe Holistic).

Incluye 3 modos de operación:
  1. CAPTURA EN VIVO (Webcam o Stream ESP32-CAM): Graba secuencias de 30 frames
     en tiempo real o en ráfaga automática, extrayendo los 258 puntos clave
     (Pose: 132, Mano Izq: 63, Mano Der: 63) y guardando los archivos .npy +
     evidencia fotográfica (.jpg) y resumen (.csv) para los entregables.
  2. IMPORTAR DESDE VIDEOS (.mp4 / .avi): Toma videos grabados con el celular
     o webcam de cada integrante y los transforma en secuencias de 30 frames .npy.
  3. IMPORTAR DESDE FOTOS (.jpg / .png): Toma fotografías estáticas de señas
     (ej. abecedario), extrae los landmarks con MediaPipe y genera la secuencia
     temporal de 30 frames .npy con ligeras variaciones espaciales.
================================================================================
"""

import os
import sys
import csv
import time
import glob
import json
from datetime import datetime
from typing import Tuple, List, Optional

import cv2
import numpy as np

try:
    import mediapipe as mp
except ImportError:
    print("[ERROR] No se encontró 'mediapipe'. Instálalo con: pip install mediapipe opencv-python numpy")
    sys.exit(1)


# ==============================================================================
# CONFIGURACIÓN GENERAL DEL DATASET
# ==============================================================================
BASE_DATASET_DIR = "datasets"
LETTERS_SUBDIR = os.path.join(BASE_DATASET_DIR, "LSC_Signos_Data")       # 126 features (manos)
WORDS_SUBDIR = os.path.join(BASE_DATASET_DIR, "LSC_words_Data_v2")       # 258 features (pose + manos)
EVIDENCE_DIR = os.path.join(BASE_DATASET_DIR, "evidencias_crudas_jpg")   # Fotos antes del entrenamiento
CSV_SUMMARY_PATH = os.path.join(BASE_DATASET_DIR, "resumen_dataset.csv")

SEQUENCE_LENGTH = 30  # 30 fotogramas por muestra (exigido por el modelo LSTM)


# ==============================================================================
# FUNCIONES DE EXTRACCIÓN CON MEDIAPIPE HOLISTIC
# ==============================================================================
mp_holistic = mp.solutions.holistic
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles


def mediapipe_detection(image: np.ndarray, model) -> Tuple[np.ndarray, object]:
    """Procesa un fotograma BGR con MediaPipe Holistic y retorna la imagen y resultados."""
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    image_rgb.flags.writeable = False
    results = model.process(image_rgb)
    image_rgb.flags.writeable = True
    image_bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
    return image_bgr, results


def draw_styled_landmarks(image: np.ndarray, results) -> None:
    """Dibuja los puntos articulares de pose y ambas manos sobre el fotograma."""
    # Pose (33 puntos)
    if results.pose_landmarks:
        mp_drawing.draw_landmarks(
            image,
            results.pose_landmarks,
            mp_holistic.POSE_CONNECTIONS,
            mp_drawing.DrawingSpec(color=(80, 22, 10), thickness=2, circle_radius=3),
            mp_drawing.DrawingSpec(color=(80, 44, 121), thickness=2, circle_radius=2),
        )
    # Mano izquierda (21 puntos)
    if results.left_hand_landmarks:
        mp_drawing.draw_landmarks(
            image,
            results.left_hand_landmarks,
            mp_holistic.HAND_CONNECTIONS,
            mp_drawing.DrawingSpec(color=(121, 22, 76), thickness=2, circle_radius=3),
            mp_drawing.DrawingSpec(color=(121, 44, 250), thickness=2, circle_radius=2),
        )
    # Mano derecha (21 puntos)
    if results.right_hand_landmarks:
        mp_drawing.draw_landmarks(
            image,
            results.right_hand_landmarks,
            mp_holistic.HAND_CONNECTIONS,
            mp_drawing.DrawingSpec(color=(245, 117, 66), thickness=2, circle_radius=3),
            mp_drawing.DrawingSpec(color=(245, 66, 230), thickness=2, circle_radius=2),
        )


def extract_keypoints(results, mode_258: bool = True) -> np.ndarray:
    """
    Extrae el vector numérico de características por fotograma:
      - Si mode_258=True (Palabras / Unificado):
          Pose (33*4 = 132) + Mano Izq (21*3 = 63) + Mano Der (21*3 = 63) = 258 float32
      - Si mode_258=False (Letras 126):
          Mano Izq (21*3 = 63) + Mano Der (21*3 = 63) = 126 float32
    """
    pose = (
        np.array([[res.x, res.y, res.z, res.visibility] for res in results.pose_landmarks.landmark], dtype=np.float32).flatten()
        if results.pose_landmarks
        else np.zeros(33 * 4, dtype=np.float32)
    )
    lh = (
        np.array([[res.x, res.y, res.z] for res in results.left_hand_landmarks.landmark], dtype=np.float32).flatten()
        if results.left_hand_landmarks
        else np.zeros(21 * 3, dtype=np.float32)
    )
    rh = (
        np.array([[res.x, res.y, res.z] for res in results.right_hand_landmarks.landmark], dtype=np.float32).flatten()
        if results.right_hand_landmarks
        else np.zeros(21 * 3, dtype=np.float32)
    )

    if mode_258:
        return np.concatenate([pose, lh, rh]).astype(np.float32)
    else:
        return np.concatenate([lh, rh]).astype(np.float32)


def has_hands_detected(results) -> bool:
    """Verifica si al menos una mano fue detectada en el fotograma."""
    return (results.left_hand_landmarks is not None) or (results.right_hand_landmarks is not None)


# ==============================================================================
# GESTIÓN DE DIRECTORIOS Y REGISTRO CSV
# ==============================================================================
def get_next_sequence_index(class_dir: str) -> int:
    """Calcula el siguiente índice numérico disponible para una nueva secuencia."""
    if not os.path.exists(class_dir):
        os.makedirs(class_dir, exist_ok=True)
        return 0
    existing = [
        int(d) for d in os.listdir(class_dir)
        if os.path.isdir(os.path.join(class_dir, d)) and d.isdigit()
    ]
    return (max(existing) + 1) if existing else 0


def log_sequence_to_csv(
    category_type: str,
    class_name: str,
    seq_id: int,
    num_features: int,
    hands_detected_ratio: float,
    source_mode: str,
    participant: str = "Integrante"
) -> None:
    """Registra la secuencia creada en un archivo CSV (evidencia para el informe y entregables)."""
    os.makedirs(BASE_DATASET_DIR, exist_ok=True)
    file_exists = os.path.isfile(CSV_SUMMARY_PATH)
    with open(CSV_SUMMARY_PATH, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow([
                "timestamp", "participante", "tipo", "clase", "secuencia_id",
                "frames", "num_features", "ratio_deteccion_manos", "modo_origen"
            ])
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            participant,
            category_type,
            class_name,
            seq_id,
            SEQUENCE_LENGTH,
            num_features,
            f"{hands_detected_ratio:.2f}",
            source_mode
        ])


# ==============================================================================
# MODO 1: CAPTURA INTERACTIVA EN VIVO (WEBCAM O ESP32-CAM)
# ==============================================================================
def run_live_capture():
    print("\n" + "=" * 70)
    print(" MODO 1: CAPTURA EN VIVO CON CÁMARA (WEBCAM O STREAM ESP32-CAM)")
    print("=" * 70)

    participant = input("Nombre del integrante que va a grabar (ej. Cristian): ").strip() or "Integrante"

    print("\nSelecciona el tipo de seña a grabar:")
    print("  [1] PALABRA o FRASE dinámica (guarda en LSC_words_Data_v2 -> 258 features)")
    print("  [2] LETRA del abecedario (guarda en LSC_Signos_Data -> 126 features)")
    tipo_op = input("Opción (1 o 2) [Por defecto 1]: ").strip() or "1"

    if tipo_op == "2":
        category_type = "letter"
        target_root = LETTERS_SUBDIR
        mode_258 = False
        num_features = 126
    else:
        category_type = "word"
        target_root = WORDS_SUBDIR
        mode_258 = True
        num_features = 258

    raw_classes = input(
        "\nIngresa la(s) seña(s) a grabar separadas por coma\n"
        "(Ejemplo: HOLA, GRACIAS, BIEN, COMO ESTAS  o  A, B, C): "
    ).strip()
    if not raw_classes:
        print("[AVISO] Debes ingresar al menos una clase.")
        return

    classes_list = [c.strip().upper() for c in raw_classes.split(",") if c.strip()]
    sequences_per_class = int(input("¿Cuántas secuencias (repeticiones de 30 frames) deseas grabar por seña? [Ej. 15]: ").strip() or "15")
    countdown_sec = float(input("Segundos de pausa/preparación entre cada repetición [Ej. 2.0]: ").strip() or "2.0")

    cam_input = input("\nFuente de cámara: presiona ENTER para Webcam (0) o escribe URL (ej. http://192.168.1.50:81/): ").strip()
    cam_source = int(cam_input) if cam_input.isdigit() else (cam_input if cam_input else 0)

    cap = cv2.VideoCapture(cam_source)
    if not cap.isOpened():
        print(f"[ERROR] No se pudo abrir la cámara en la fuente: {cam_source}")
        return

    print("\n" + "-" * 70)
    print("CONTROLES EN LA VENTANA DE VIDEO:")
    print("  [ESPACIO] : Iniciar ráfaga de grabación para la seña actual")
    print("  [N]       : Saltar a la siguiente seña")
    print("  [Q / ESC] : Salir y guardar progreso")
    print("-" * 70)

    with mp_holistic.Holistic(
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    ) as holistic:

        for class_name in classes_list:
            class_dir = os.path.join(target_root, class_name)
            os.makedirs(class_dir, exist_ok=True)
            evidence_class_dir = os.path.join(EVIDENCE_DIR, class_name)
            os.makedirs(evidence_class_dir, exist_ok=True)

            # Esperar a que el usuario presione ESPACIO para empezar a grabar esta clase
            waiting = True
            while waiting and cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                frame = cv2.flip(frame, 1)
                image, results = mediapipe_detection(frame, holistic)
                draw_styled_landmarks(image, results)

                existing_count = len([
                    d for d in os.listdir(class_dir)
                    if os.path.isdir(os.path.join(class_dir, d)) and d.isdigit()
                ])

                # Interfaz gráfica superior
                cv2.rectangle(image, (0, 0), (image.shape[1], 95), (25, 25, 25), -1)
                cv2.putText(
                    image,
                    f"SENA ACTUAL: {class_name} ({category_type.upper()} - {num_features} feats)",
                    (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 180), 2, cv2.LINE_AA
                )
                cv2.putText(
                    image,
                    f"Muestras guardadas: {existing_count} | Meta de esta sesion: +{sequences_per_class}",
                    (15, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA
                )
                cv2.putText(
                    image,
                    "Presiona [ESPACIO] para grabar | [N] Siguiente sena | [Q] Salir",
                    (15, 84), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (80, 200, 255), 1, cv2.LINE_AA
                )

                cv2.imshow("Recolector de Dataset Propio LSC - UFPSO", image)
                key = cv2.waitKey(15) & 0xFF
                if key == ord(" "):
                    waiting = False
                elif key in (ord("n"), ord("N")):
                    break
                elif key in (ord("q"), ord("Q"), 27):
                    cap.release()
                    cv2.destroyAllWindows()
                    print("\n[INFO] Grabación finalizada por el usuario.")
                    return

            if waiting:
                # Saltó a la siguiente clase con 'N'
                continue

            # Grabar las N secuencias de esta clase
            for rep in range(sequences_per_class):
                seq_id = get_next_sequence_index(class_dir)
                seq_folder = os.path.join(class_dir, str(seq_id))
                os.makedirs(seq_folder, exist_ok=True)

                # Fase de cuenta regresiva visual antes de cada secuencia
                start_wait = time.time()
                while (time.time() - start_wait) < countdown_sec:
                    ret, frame = cap.read()
                    if not ret:
                        break
                    frame = cv2.flip(frame, 1)
                    image, results = mediapipe_detection(frame, holistic)
                    draw_styled_landmarks(image, results)

                    remaining = max(0.0, countdown_sec - (time.time() - start_wait))
                    cv2.rectangle(image, (0, 0), (image.shape[1], 90), (20, 60, 140), -1)
                    cv2.putText(
                        image,
                        f"PREPARATE PARA: '{class_name}' (Muestra {rep + 1}/{sequences_per_class})",
                        (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (255, 255, 255), 2, cv2.LINE_AA
                    )
                    cv2.putText(
                        image,
                        f"Iniciando captura en {remaining:.1f} seg...",
                        (15, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2, cv2.LINE_AA
                    )
                    cv2.imshow("Recolector de Dataset Propio LSC - UFPSO", image)
                    if (cv2.waitKey(10) & 0xFF) in (ord("q"), ord("Q"), 27):
                        cap.release()
                        cv2.destroyAllWindows()
                        return

                # Captura de los 30 frames de la secuencia
                hands_detected_frames = 0
                for frame_num in range(SEQUENCE_LENGTH):
                    ret, frame = cap.read()
                    if not ret:
                        break
                    frame = cv2.flip(frame, 1)
                    raw_frame_copy = frame.copy()
                    image, results = mediapipe_detection(frame, holistic)
                    draw_styled_landmarks(image, results)

                    if has_hands_detected(results):
                        hands_detected_frames += 1

                    # Extraer y guardar archivo .npy
                    keypoints = extract_keypoints(results, mode_258=mode_258)
                    npy_path = os.path.join(seq_folder, f"{frame_num}.npy")
                    np.save(npy_path, keypoints)

                    # Guardar el frame central (frame 15) como evidencia fotográfica JPG
                    if frame_num == SEQUENCE_LENGTH // 2:
                        jpg_path = os.path.join(evidence_class_dir, f"{class_name}_seq{seq_id}_frame15.jpg")
                        cv2.imwrite(jpg_path, raw_frame_copy)

                    # Barra de progreso visual
                    progress = int(((frame_num + 1) / SEQUENCE_LENGTH) * (image.shape[1] - 30))
                    cv2.rectangle(image, (0, 0), (image.shape[1], 85), (0, 110, 30), -1)
                    cv2.putText(
                        image,
                        f"GRABANDO '{class_name}' | Secuencia #{seq_id} ({rep + 1}/{sequences_per_class})",
                        (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2, cv2.LINE_AA
                    )
                    cv2.putText(
                        image,
                        f"Fotograma: {frame_num + 1}/{SEQUENCE_LENGTH}",
                        (15, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (200, 255, 200), 1, cv2.LINE_AA
                    )
                    cv2.rectangle(image, (15, 68), (15 + progress, 80), (0, 255, 100), -1)

                    cv2.imshow("Recolector de Dataset Propio LSC - UFPSO", image)
                    if (cv2.waitKey(1) & 0xFF) in (ord("q"), ord("Q"), 27):
                        cap.release()
                        cv2.destroyAllWindows()
                        return

                ratio = hands_detected_frames / float(SEQUENCE_LENGTH)
                log_sequence_to_csv(
                    category_type=category_type,
                    class_name=class_name,
                    seq_id=seq_id,
                    num_features=num_features,
                    hands_detected_ratio=ratio,
                    source_mode="live_camera",
                    participant=participant
                )
                print(
                    f"  [OK] Guardada {class_name} -> Secuencia #{seq_id} "
                    f"(30 archivos .npy | Detección manos: {ratio * 100:.0f}%)"
                )

    cap.release()
    cv2.destroyAllWindows()
    print("\n[ÉXITO] Captura en vivo finalizada. Resumen actualizado en:", CSV_SUMMARY_PATH)


# ==============================================================================
# MODO 2: CONVERTIR VIDEOS PROPIOS (.MP4 / .AVI) A SECUENCIAS .NPY
# ==============================================================================
def run_video_folder_import():
    print("\n" + "=" * 70)
    print(" MODO 2: IMPORTAR VIDEOS PROPIOS (.MP4, .AVI, .MOV) A .NPY")
    print("=" * 70)
    print("Estructura esperada de tu carpeta de videos:")
    print("  mis_videos/")
    print("    ├── HOLA/       (contiene video1.mp4, video2.mp4...)")
    print("    └── GRACIAS/    (contiene video1.mp4, video2.mp4...)")
    print("-" * 70)

    src_dir = input("Ruta de la carpeta raíz que contiene las subcarpetas de videos: ").strip().strip('"')
    if not os.path.isdir(src_dir):
        print(f"[ERROR] No existe el directorio: {src_dir}")
        return

    participant = input("Nombre del integrante / origen (ej. Equipo): ").strip() or "Equipo"
    tipo_op = input("¿Son [1] Palabras (258 features) o [2] Letras (126 features)? [Por defecto 1]: ").strip() or "1"
    mode_258 = (tipo_op != "2")
    category_type = "word" if mode_258 else "letter"
    target_root = WORDS_SUBDIR if mode_258 else LETTERS_SUBDIR
    num_features = 258 if mode_258 else 126

    class_folders = [
        d for d in sorted(os.listdir(src_dir))
        if os.path.isdir(os.path.join(src_dir, d))
    ]
    if not class_folders:
        print("[ERROR] No se encontraron subcarpetas de clases dentro de:", src_dir)
        return

    total_created = 0
    with mp_holistic.Holistic(
        static_image_mode=False,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    ) as holistic:
        for class_name in class_folders:
            clean_name = class_name.strip().upper()
            src_class_path = os.path.join(src_dir, class_name)
            dst_class_path = os.path.join(target_root, clean_name)
            os.makedirs(dst_class_path, exist_ok=True)

            video_files = []
            for ext in ("*.mp4", "*.avi", "*.mov", "*.mkv", "*.MP4", "*.MOV"):
                video_files.extend(glob.glob(os.path.join(src_class_path, ext)))

            print(f"\nProcesando clase '{clean_name}': {len(video_files)} videos encontrados...")
            for vf in sorted(video_files):
                cap = cv2.VideoCapture(vf)
                raw_frames = []
                while cap.isOpened():
                    ret, frame = cap.read()
                    if not ret:
                        break
                    raw_frames.append(frame)
                cap.release()

                if len(raw_frames) == 0:
                    continue

                # Muestrear uniformemente 30 frames a lo largo del video
                indices = np.linspace(0, len(raw_frames) - 1, SEQUENCE_LENGTH, dtype=int)
                seq_id = get_next_sequence_index(dst_class_path)
                seq_folder = os.path.join(dst_class_path, str(seq_id))
                os.makedirs(seq_folder, exist_ok=True)

                hands_detected = 0
                for frame_idx, src_idx in enumerate(indices):
                    frame = raw_frames[src_idx]
                    _, results = mediapipe_detection(frame, holistic)
                    if has_hands_detected(results):
                        hands_detected += 1
                    kp = extract_keypoints(results, mode_258=mode_258)
                    np.save(os.path.join(seq_folder, f"{frame_idx}.npy"), kp)

                ratio = hands_detected / float(SEQUENCE_LENGTH)
                log_sequence_to_csv(
                    category_type=category_type,
                    class_name=clean_name,
                    seq_id=seq_id,
                    num_features=num_features,
                    hands_detected_ratio=ratio,
                    source_mode=f"video:{os.path.basename(vf)}",
                    participant=participant
                )
                total_created += 1
                print(f"  [OK] {os.path.basename(vf)} -> Secuencia #{seq_id} (Manos: {ratio * 100:.0f}%)")

    print(f"\n[ÉXITO] Se generaron {total_created} secuencias de 30 frames (.npy) a partir de tus videos.")


# ==============================================================================
# MODO 3: CONVERTIR FOTOS ESTÁTICAS (.JPG / .PNG) A SECUENCIAS DE 30 FRAMES .NPY
# ==============================================================================
def run_photo_folder_import():
    print("\n" + "=" * 70)
    print(" MODO 3: CONVERTIR FOTOS ESTÁTICAS (.JPG / .PNG) A SECUENCIAS .NPY")
    print("=" * 70)
    print("Ideal si ya tomaron fotos de señas estáticas (ej. vocales o abecedario).")
    print("Por cada foto, MediaPipe extrae los puntos clave de la mano/cuerpo y")
    print("construye la carpeta de 30 archivos .npy con micro-variación realista.")
    print("\nEstructura esperada de tu carpeta de fotos:")
    print("  mis_fotos/")
    print("    ├── A/   (foto1.jpg, foto2.jpg...)")
    print("    └── B/   (foto1.jpg, foto2.jpg...)")
    print("-" * 70)

    src_dir = input("Ruta de la carpeta raíz que contiene las subcarpetas de fotos: ").strip().strip('"')
    if not os.path.isdir(src_dir):
        print(f"[ERROR] No existe el directorio: {src_dir}")
        return

    participant = input("Nombre del integrante / origen (ej. Equipo): ").strip() or "Equipo"
    tipo_op = input("¿Guardar como [1] Letras (LSC_Signos_Data - 126 feats) o [2] Palabras (258 feats)? [Por defecto 1]: ").strip() or "1"
    mode_258 = (tipo_op == "2")
    category_type = "word" if mode_258 else "letter"
    target_root = WORDS_SUBDIR if mode_258 else LETTERS_SUBDIR
    num_features = 258 if mode_258 else 126

    class_folders = [
        d for d in sorted(os.listdir(src_dir))
        if os.path.isdir(os.path.join(src_dir, d))
    ]
    if not class_folders:
        print("[ERROR] No se encontraron subcarpetas dentro de:", src_dir)
        return

    total_created = 0
    with mp_holistic.Holistic(
        static_image_mode=True,
        min_detection_confidence=0.4
    ) as holistic:
        for class_name in class_folders:
            clean_name = class_name.strip().upper()
            src_class_path = os.path.join(src_dir, class_name)
            dst_class_path = os.path.join(target_root, clean_name)
            os.makedirs(dst_class_path, exist_ok=True)

            photo_files = []
            for ext in ("*.jpg", "*.jpeg", "*.png", "*.JPG", "*.JPEG", "*.PNG"):
                photo_files.extend(glob.glob(os.path.join(src_class_path, ext)))

            print(f"\nProcesando clase '{clean_name}': {len(photo_files)} fotos encontradas...")
            for pf in sorted(photo_files):
                img = cv2.imread(pf)
                if img is None:
                    continue

                _, results = mediapipe_detection(img, holistic)
                base_kp = extract_keypoints(results, mode_258=mode_258)
                detected = 1.0 if has_hands_detected(results) else 0.0

                seq_id = get_next_sequence_index(dst_class_path)
                seq_folder = os.path.join(dst_class_path, str(seq_id))
                os.makedirs(seq_folder, exist_ok=True)

                # Generar los 30 frames a partir del vector base con micro-fluctuación natural de cámara (sigma=0.002)
                for frame_idx in range(SEQUENCE_LENGTH):
                    if frame_idx == 0:
                        frame_kp = base_kp.copy()
                    else:
                        noise = np.random.normal(0.0, 0.002, size=base_kp.shape).astype(np.float32)
                        # No añadir ruido a coordenadas que son exactamente 0 (mano no presente)
                        mask = (base_kp != 0.0).astype(np.float32)
                        frame_kp = base_kp + (noise * mask)
                    np.save(os.path.join(seq_folder, f"{frame_idx}.npy"), frame_kp.astype(np.float32))

                log_sequence_to_csv(
                    category_type=category_type,
                    class_name=clean_name,
                    seq_id=seq_id,
                    num_features=num_features,
                    hands_detected_ratio=detected,
                    source_mode=f"photo:{os.path.basename(pf)}",
                    participant=participant
                )
                total_created += 1

            print(f"  [OK] Clase '{clean_name}' completada.")

    print(f"\n[ÉXITO] Se convirtieron {total_created} fotos en secuencias de 30 archivos .npy.")


# ==============================================================================
# MODO 4: INSPECCIONAR Y VERIFICAR EL ESTADO DEL DATASET PROPIO
# ==============================================================================
def inspect_dataset():
    print("\n" + "=" * 70)
    print(" ESTADO ACTUAL DEL DATASET EN 'datasets/'")
    print("=" * 70)
    total_seqs = 0
    for label, subdir, feats in [
        ("LETRAS (LSC_Signos_Data)", LETTERS_SUBDIR, 126),
        ("PALABRAS (LSC_words_Data_v2)", WORDS_SUBDIR, 258),
    ]:
        print(f"\n>>> {label} (Esperado: {feats} features):")
        if not os.path.exists(subdir):
            print("    (Directorio aún no creado)")
            continue
        classes = sorted([
            d for d in os.listdir(subdir)
            if os.path.isdir(os.path.join(subdir, d))
        ])
        if not classes:
            print("    (Sin clases registradas)")
            continue
        for c in classes:
            c_path = os.path.join(subdir, c)
            seqs = [
                s for s in os.listdir(c_path)
                if os.path.isdir(os.path.join(c_path, s))
            ]
            total_seqs += len(seqs)
            print(f"    - {c:<18}: {len(seqs):>4} secuencias ({len(seqs) * SEQUENCE_LENGTH} archivos .npy)")

    print("-" * 70)
    print(f"TOTAL GENERAL: {total_seqs} secuencias ({total_seqs * SEQUENCE_LENGTH} archivos .npy)")
    if os.path.exists(CSV_SUMMARY_PATH):
        print(f"Resumen CSV disponible en: {CSV_SUMMARY_PATH}")
    print("=" * 70)


# ==============================================================================
# MENÚ PRINCIPAL
# ==============================================================================
def main():
    while True:
        print("\n" + "=" * 70)
        print(" SISTEMA DE CREACIÓN DE DATASET PROPIO LSC (Conv1D + Bi-LSTM)")
        print("=" * 70)
        print("  1. Grabar dataset en vivo con Webcam / ESP32-CAM (Secuencias de 30 frames)")
        print("  2. Convertir carpeta de VIDEOS (.mp4/.avi) a secuencias .npy")
        print("  3. Convertir carpeta de FOTOS (.jpg/.png) a secuencias .npy")
        print("  4. Auditar / Ver resumen de muestras actuales en 'datasets/'")
        print("  5. Salir")
        print("=" * 70)
        op = input("Selecciona una opción (1-5): ").strip()

        if op == "1":
            run_live_capture()
        elif op == "2":
            run_video_folder_import()
        elif op == "3":
            run_photo_folder_import()
        elif op == "4":
            inspect_dataset()
        elif op == "5":
            print("Saliendo del recolector...")
            break
        else:
            print("[AVISO] Opción no válida.")


if __name__ == "__main__":
    main()
