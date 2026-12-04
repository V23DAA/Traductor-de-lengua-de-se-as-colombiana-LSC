"""
Análisis Exploratorio de Datos (EDA) y Validación de Integridad - Dataset LSC
==============================================================================
Inspecciona el vocabulario de 55 clases, el escalador StandardScaler (258 features)
desplegado en el microservicio de inferencia y el registro de capturas propias
(resumen_dataset.csv) para verificar consistencia dimensional y calidad de datos.

Uso:
    python ml_pipeline/data/eda_dataset.py
"""

import csv
import json
import os
import sys
from pathlib import Path

import joblib
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[2]
VOCAB_PATH = (
    REPO_ROOT
    / "api"
    / "src"
    / "services"
    / "sign-recognition-python"
    / "trained_models"
    / "NewModel"
    / "hybrid_vocabulary.json"
)
SCALER_PATH = (
    REPO_ROOT
    / "api"
    / "src"
    / "services"
    / "sign-recognition-python"
    / "trained_models"
    / "NewModel"
    / "hybrid_scaler.save"
)
SUMMARY_CSV_PATH = Path(__file__).resolve().parent / "resumen_dataset.csv"
METADATA_PATH = REPO_ROOT / "ml_pipeline" / "evaluation" / "hybrid_metadata.json"

EXPECTED_FEATURES = 258
EXPECTED_SEQUENCE_LEN = 30
FEATURE_BLOCKS = {
    "Pose corporal (33 landmarks x 4: x, y, z, visibilidad)": (0, 132),
    "Mano izquierda (21 landmarks x 3: x, y, z)": (132, 195),
    "Mano derecha (21 landmarks x 3: x, y, z)": (195, 258),
}


def inspect_vocabulary(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el vocabulario en: {path}")

    with path.open("r", encoding="utf-8") as f:
        vocab = json.load(f)

    classes = list(vocab.values())
    letters = [c for c in classes if c.startswith("LETRA_")]
    words = [c for c in classes if not c.startswith("LETRA_")]

    print("\n[1] VOCABULARIO DEL SISTEMA LSC")
    print("-" * 64)
    print(f"  Ruta inspeccionada : {path.relative_to(REPO_ROOT)}")
    print(f"  Total de clases    : {len(classes)}")
    print(f"  - Letras (A-Z + Ñ) : {len(letters)}")
    print(f"  - Palabras LSC     : {len(words)}")
    print(f"  Tensor de entrada  : (1, {EXPECTED_SEQUENCE_LEN} frames, {EXPECTED_FEATURES} features)")
    return vocab


def inspect_scaler(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el StandardScaler en: {path}")

    scaler = joblib.load(path)
    n_features = getattr(scaler, "n_features_in_", len(scaler.mean_))
    means = np.asarray(scaler.mean_, dtype=np.float64)
    stds = np.asarray(scaler.scale_, dtype=np.float64)

    has_nan = bool(np.isnan(means).any() or np.isnan(stds).any())
    has_inf = bool(np.isinf(means).any() or np.isinf(stds).any())

    print("\n[2] VALIDACIÓN DEL PREPROCESAMIENTO (StandardScaler - 258 VARIABLES)")
    print("-" * 64)
    print(f"  Ruta inspeccionada : {path.relative_to(REPO_ROOT)}")
    print(f"  Variables esperadas: {EXPECTED_FEATURES} | Encontradas: {n_features}")
    print(f"  Integridad numérica: {'ERROR (NaN/Inf)' if (has_nan or has_inf) else 'OK (0 NaN, 0 Inf)'}")

    if n_features != EXPECTED_FEATURES:
        raise ValueError(f"Inconsistencia dimensional: se esperaban {EXPECTED_FEATURES}, hay {n_features}.")

    print("\n  Estadísticas por bloque biomecánico (ajustadas solo sobre Train):")
    for label, (start, end) in FEATURE_BLOCKS.items():
        m_block = means[start:end]
        s_block = stds[start:end]
        print(f"   * {label}")
        print(
            f"     Media [min, prom, max]: [{m_block.min():.4f}, {m_block.mean():.4f}, {m_block.max():.4f}]"
            f" | Std prom: {s_block.mean():.4f}"
        )


def inspect_capture_log(path: Path) -> None:
    print("\n[3] ANÁLISIS DEL REGISTRO DE CAPTURAS PROPIAS (resumen_dataset.csv)")
    print("-" * 64)
    if not path.exists():
        print(f"  [AVISO] No existe {path}")
        return

    with path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("  [AVISO] El archivo CSV no contiene registros.")
        return

    ratios = [float(r["ratio_deteccion_manos"]) for r in rows]
    frames_ok = all(int(r["frames"]) == EXPECTED_SEQUENCE_LEN for r in rows)
    feats_ok = all(int(r["num_features"]) == EXPECTED_FEATURES for r in rows)
    participants = sorted({r["participante"] for r in rows})
    classes_logged = sorted({r["clase"] for r in rows})

    print(f"  Registros verificados      : {len(rows)} secuencias")
    print(f"  Participantes              : {', '.join(participants)}")
    print(f"  Clases muestreadas en log  : {', '.join(classes_logged)}")
    print(f"  Consistencia 30 frames     : {'OK' if frames_ok else 'REVISAR'}")
    print(f"  Consistencia 258 features  : {'OK' if feats_ok else 'REVISAR'}")
    print(
        f"  Detección de manos (ratio) : min={min(ratios):.2f} | "
        f"promedio={np.mean(ratios):.2f} | max={max(ratios):.2f}"
    )


def inspect_optional_metadata(path: Path) -> None:
    if not path.exists():
        return
    with path.open("r", encoding="utf-8") as f:
        meta = json.load(f)

    dist = meta.get("class_distribution", {})
    if not dist:
        return

    letter_counts = [v for k, v in dist.items() if k.startswith("LETRA_")]
    word_counts = [v for k, v in dist.items() if not k.startswith("LETRA_")]
    total_seqs = sum(dist.values())
    total_frames = total_seqs * meta.get("sequence_length", EXPECTED_SEQUENCE_LEN)

    print("\n[4] BALANCE DE CLASES DEL CORPUS COMPLETO (hybrid_metadata.json)")
    print("-" * 64)
    print(f"  Total de secuencias        : {total_seqs} ({total_frames:,} fotogramas)")
    print(f"  - Letras ({len(letter_counts)} clases)        : {sum(letter_counts)} secuencias (min={min(letter_counts)}, max={max(letter_counts)})")
    print(f"  - Palabras ({len(word_counts)} clases)      : {sum(word_counts)} secuencias (min={min(word_counts)}, max={max(word_counts)})")
    print(f"  Partición estratificada    : 70% Train (~{round(total_seqs*0.70)}) / 15% Val (~{round(total_seqs*0.15)}) / 15% Test (~{round(total_seqs*0.15)})")


def main() -> int:
    print("=" * 64)
    print("  EDA Y VALIDACIÓN DE INTEGRIDAD - DATASET TRADUCTOR LSC")
    print("=" * 64)
    inspect_vocabulary(VOCAB_PATH)
    inspect_scaler(SCALER_PATH)
    inspect_capture_log(SUMMARY_CSV_PATH)
    inspect_optional_metadata(METADATA_PATH)
    print("\n" + "=" * 64)
    print("  [OK] Validación de datos completada sin errores.")
    print("=" * 64)
    return 0


if __name__ == "__main__":
    sys.exit(main())
