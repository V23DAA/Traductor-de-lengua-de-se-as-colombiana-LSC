from collections import Counter, deque
from typing import Deque, Optional, Tuple


class PredictionSmoother:
    """
    Estabiliza la predicción con un voto por mayoría sobre las últimas inferencias.

    El modelo se ejecuta en cada frame sobre una ventana deslizante, así que mientras
    se pasa de una seña a otra la etiqueta salta de clase en clase. Solo se entrega
    una etiqueta cuando reúne más de la mitad de los votos de la ventana.
    """

    def __init__(self, window_size: int = 7):
        self.window_size = max(1, int(window_size))
        self.min_votes = self.window_size // 2 + 1
        self.history: Deque[Tuple[str, float]] = deque(maxlen=self.window_size)

    def update(self, label: str, confidence: float) -> Optional[Tuple[str, float]]:
        """
        Registra una inferencia y devuelve (etiqueta, confianza media) de la clase
        con mayoría en la ventana, o None mientras ninguna la tenga.
        """
        self.history.append((label, float(confidence)))

        winner, votes = Counter(item[0] for item in self.history).most_common(1)[0]
        if votes < self.min_votes:
            return None

        confidences = [conf for name, conf in self.history if name == winner]
        return winner, sum(confidences) / len(confidences)

    def reset(self):
        """Olvida el historial; se usa al perder las manos o reiniciar el clasificador."""
        self.history.clear()
