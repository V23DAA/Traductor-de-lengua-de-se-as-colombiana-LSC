"""
Mide la inferencia del clasificador sobre el modelo real y la compara con el camino
anterior (escalado frame a frame + model.predict), comprobando que ambos entregan
la misma clase y la misma confianza.

Uso, desde api/src/services/sign-recognition-python y con el entorno activado:

    python -m scripts.benchmark_inference
"""

import os
import statistics
import time

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import numpy as np

from app.models.hybrid_sign_classifier import HybridSignClassifier

MODEL_DIR = "trained_models/NewModel"
RUNS = 200
WARM_UP_RUNS = 10


def predict_baseline(classifier: HybridSignClassifier, sequence_array: np.ndarray):
    """
    Reproduce la inferencia tal como estaba antes de optimizarla, para tener contra
    qué comparar tiempos y resultados.
    """
    seq_scaled = []
    for frame in sequence_array[0]:
        seq_scaled.append(classifier.scaler.transform(frame.reshape(1, -1))[0])

    seq_scaled = np.expand_dims(np.array(seq_scaled, dtype=np.float32), axis=0)
    preds = classifier.model.predict(seq_scaled, verbose=0)

    class_id = int(np.argmax(preds[0]))
    return classifier.classes[class_id], float(np.max(preds[0]))


def measure(predict, sequences):
    """Devuelve los resultados y el tiempo de cada inferencia en milisegundos."""
    results, times_ms = [], []
    for sequence in sequences:
        start = time.perf_counter()
        results.append(predict(sequence))
        times_ms.append((time.perf_counter() - start) * 1000)
    return results, times_ms


def describe(name: str, times_ms):
    ordered = sorted(times_ms)
    p95 = ordered[int(len(ordered) * 0.95) - 1]
    print(
        f"{name:<10} media {statistics.mean(times_ms):7.2f} ms | "
        f"mediana {statistics.median(times_ms):7.2f} ms | p95 {p95:7.2f} ms"
    )


def main():
    classifier = HybridSignClassifier(
        model_path=f"{MODEL_DIR}/best_hybrid_model.keras",
        vocab_path=f"{MODEL_DIR}/hybrid_vocabulary.json",
        scaler_path=f"{MODEL_DIR}/hybrid_scaler.save",
    )

    # Los landmarks de MediaPipe vienen normalizados, por eso el rango [0, 1]
    rng = np.random.default_rng(seed=7)
    shape = (1, classifier.sequence_length, classifier.num_features)
    sequences = [rng.random(shape, dtype=np.float32) for _ in range(RUNS)]

    for sequence in sequences[:WARM_UP_RUNS]:
        predict_baseline(classifier, sequence)
        classifier.predict(sequence)

    baseline_results, baseline_ms = measure(
        lambda sequence: predict_baseline(classifier, sequence), sequences
    )
    current_results, current_ms = measure(classifier.predict, sequences)

    same_class = sum(
        before[0] == after[0]
        for before, after in zip(baseline_results, current_results)
    )
    max_diff = max(
        abs(before[1] - after[1])
        for before, after in zip(baseline_results, current_results)
    )

    print(f"\nSecuencias evaluadas: {RUNS} | parámetros: {classifier.model.count_params():,}")
    describe("Anterior", baseline_ms)
    describe("Actual", current_ms)
    print(
        f"Aceleración: {statistics.median(baseline_ms) / statistics.median(current_ms):.1f}x "
        f"(sobre la mediana)"
    )
    print(
        f"Misma clase en {same_class}/{RUNS} | "
        f"diferencia máxima de confianza: {max_diff:.2e}"
    )


if __name__ == "__main__":
    main()
