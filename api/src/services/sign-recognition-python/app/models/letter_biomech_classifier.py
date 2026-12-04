"""
Clasificador biomecánico de dactilología LSC (27 letras A-Z + Ñ)
invariante a posición en pantalla, escala/distancia y lateralidad (mano derecha/izquierda).

Opera directamente sobre los 21 landmarks 3D de la mano extraídos por MediaPipe Holistic
y la ventana temporal reciente (para letras dinámicas J, Z y Ñ).
"""

from typing import Tuple
import numpy as np


def _angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Ángulo en grados en el vértice b formado por los vectores (a-b) y (c-b)."""
    v1 = a - b
    v2 = c - b
    n1 = float(np.linalg.norm(v1))
    n2 = float(np.linalg.norm(v2))
    if n1 < 1e-6 or n2 < 1e-6:
        return 0.0
    cos_val = float(np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0))
    return float(np.degrees(np.arccos(cos_val)))


class LetterBiomechClassifier:
    """Clasifica las 27 letras del abecedario LSC a partir de geometría relativa de la mano."""

    # Índices MediaPipe Hands:
    # 0: wrist
    # 1-4: thumb (CMC, MCP, IP, TIP)
    # 5-8: index (MCP, PIP, DIP, TIP)
    # 9-12: middle
    # 13-16: ring
    # 17-20: pinky

    def _extract_active_hand_sequence(self, seq_258: np.ndarray) -> Tuple[np.ndarray, bool]:
        """
        Devuelve la secuencia (T, 21, 3) de la mano dominante activa y si es mano izquierda.
        Espeja el eje X si es mano izquierda para normalizar lateralidad.
        """
        lh = seq_258[:, 132:195].reshape(-1, 21, 3)
        rh = seq_258[:, 195:258].reshape(-1, 21, 3)

        rh_energy = float(np.abs(rh).sum())
        lh_energy = float(np.abs(lh).sum())

        if rh_energy >= lh_energy and rh_energy > 1e-4:
            return rh.copy(), False
        if lh_energy > 1e-4:
            lh_norm = lh.copy()
            lh_norm[:, :, 0] = 1.0 - lh_norm[:, :, 0]
            return lh_norm, True
        return np.zeros((seq_258.shape[0], 21, 3), dtype=np.float32), False

    def _finger_features(self, hand: np.ndarray, aspect_ratio: float = 1.0) -> dict:
        """Extrae características geométricas invariantes a traslación, escala y relación de aspecto."""
        # Corregir relación de aspecto (ancho/alto) para que 1 unidad en X == 1 unidad en Y
        hand_iso = hand.copy()
        hand_iso[:, 0] = hand_iso[:, 0] * float(aspect_ratio)
        wrist = hand_iso[0]
        # Escala de referencia: tamaño de la palma (muñeca -> nudillo medio)
        palm_size = float(np.linalg.norm(hand_iso[9, :2] - wrist[:2]))
        if palm_size < 1e-4:
            palm_size = 1.0

        def dist(i: int, j: int) -> float:
            return float(np.linalg.norm(hand_iso[i, :2] - hand_iso[j, :2])) / palm_size

        def finger_state(mcp: int, pip: int, dip: int, tip: int) -> dict:
            ang_pip = _angle_deg(hand_iso[mcp, :2], hand_iso[pip, :2], hand_iso[dip, :2])
            ang_dip = _angle_deg(hand_iso[pip, :2], hand_iso[dip, :2], hand_iso[tip, :2])
            d_tip = dist(tip, 0)
            d_pip = dist(pip, 0)
            d_mcp = dist(mcp, 0)
            # Vector dirección del dedo (nudillo -> punta)
            vec = (hand_iso[tip, :2] - hand_iso[mcp, :2]) / palm_size
            extended = (
                ang_pip > 135.0
                and ang_dip > 130.0
                and d_tip > d_pip * 1.08
                and d_tip > d_mcp * 1.32
            )
            # Doblado hacia abajo (como M, N, Ñ, P, Q)
            pointing_down = (vec[1] > 0.30 and d_tip > 0.40)
            # Apuntando horizontalmente (como G, H)
            pointing_horiz = (abs(vec[0]) > abs(vec[1]) * 1.20 and ang_pip > 130.0 and d_tip > d_mcp * 1.10)
            # Curvado en arco (como C, O, E, X)
            curved = (not extended) and (80.0 <= ang_pip <= 155.0) and (d_tip > 0.85)
            # Plegado totalmente contra la palma
            folded = (not extended) and (not pointing_horiz) and (d_tip <= d_pip * 1.15 or ang_pip < 105.0)
            return {
                "extended": extended,
                "folded": folded,
                "curved": curved,
                "pointing_down": pointing_down,
                "pointing_horiz": pointing_horiz,
                "ang_pip": ang_pip,
                "ang_dip": ang_dip,
                "d_tip": d_tip,
                "vec": vec,
            }

        idx = finger_state(5, 6, 7, 8)
        mid = finger_state(9, 10, 11, 12)
        rng = finger_state(13, 14, 15, 16)
        pnk = finger_state(17, 18, 19, 20)

        # Pulgar: extensión, separación del índice y posición respecto a la palma
        thumb_ang = _angle_deg(hand_iso[1, :2], hand_iso[2, :2], hand_iso[4, :2])
        thumb_to_index_mcp = dist(4, 5)
        thumb_to_pinky_mcp = dist(4, 17)
        thumb_to_mid_pip = dist(4, 10)
        thumb_vec = (hand_iso[4, :2] - hand_iso[2, :2]) / palm_size

        # Invariante geométrico: si la punta del pulgar (4) está por fuera del borde del índice (5)
        # respecto al eje meñique(17) -> índice(5), NO está cruzado sobre la palma.
        palm_axis = float(hand_iso[5, 0] - hand_iso[17, 0])
        thumb_outside_palm = ((float(hand_iso[4, 0] - hand_iso[5, 0]) * palm_axis) > -0.01 * palm_size)

        # Pulgar extendido hacia afuera lateralmente (L, Y, G)
        thumb_out = (
            thumb_ang > 140.0
            and thumb_outside_palm
            and (thumb_to_index_mcp > 0.35 or thumb_to_pinky_mcp > 1.05)
        )
        # Pulgar erguido al costado del puño (A)
        thumb_upright_side = (
            thumb_vec[1] < -0.35
            and thumb_outside_palm
            and thumb_ang > 130.0
        )
        # Pulgar cruzado al frente de la palma / sobre los dedos (B, S, E, D)
        thumb_crossed = (not thumb_outside_palm) or (thumb_to_mid_pip < 0.42)

        return {
            "palm_size": palm_size,
            "index": idx,
            "middle": mid,
            "ring": rng,
            "pinky": pnk,
            "thumb_ang": thumb_ang,
            "thumb_out": thumb_out,
            "thumb_upright_side": thumb_upright_side,
            "thumb_crossed": thumb_crossed,
            "thumb_vec": thumb_vec,
            "d_thumb_index_tip": dist(4, 8),
            "d_thumb_middle_tip": dist(4, 12),
            "d_thumb_ring_tip": dist(4, 16),
            "d_thumb_pinky_tip": dist(4, 20),
            "d_index_middle_tip": dist(8, 12),
            "d_middle_ring_tip": dist(12, 16),
            "d_ring_pinky_tip": dist(16, 20),
            "index_tip_x": float(hand_iso[8, 0]),
            "middle_tip_x": float(hand_iso[12, 0]),
            "index_mcp_x": float(hand_iso[5, 0]),
            "middle_mcp_x": float(hand_iso[9, 0]),
            "wrist_y": float(wrist[1]),
            "mid_mcp_y": float(hand_iso[9, 1]),
        }

    def predict(self, sequence_array: np.ndarray, aspect_ratio: float = 1.0) -> Tuple[str, float]:
        """
        Recibe sequence_array de forma (1, 30, 258) y devuelve (etiqueta_LETRA, confianza).
        """
        seq = sequence_array[0]
        hand_seq, _ = self._extract_active_hand_sequence(seq)

        # Filtrar frames válidos (con mano detectada)
        valid_mask = np.abs(hand_seq).sum(axis=(1, 2)) > 1e-4
        if valid_mask.sum() < 5:
            return "BAJA_CONFIANZA", 0.0

        valid_hands = hand_seq[valid_mask]
        # Usar la mediana de los últimos 10 frames válidos para máxima estabilidad
        recent = valid_hands[-min(10, len(valid_hands)):]
        hand_med = np.median(recent, axis=0)

        f = self._finger_features(hand_med, aspect_ratio=aspect_ratio)
        idx, mid, rng, pnk = f["index"], f["middle"], f["ring"], f["pinky"]

        # Trayectoria temporal para letras dinámicas (J, Z, Ñ)
        motion_x_pinky = float(valid_hands[:, 20, 0].ptp()) * float(aspect_ratio) / f["palm_size"]
        motion_y_pinky = float(valid_hands[:, 20, 1].ptp()) / f["palm_size"]
        motion_x_index = float(valid_hands[:, 8, 0].ptp()) * float(aspect_ratio) / f["palm_size"]
        motion_y_index = float(valid_hands[:, 8, 1].ptp()) / f["palm_size"]
        motion_x_wrist = float(valid_hands[:, 0, 0].ptp()) * float(aspect_ratio) / f["palm_size"]

        # Orientación global de la mano (si la palma apunta hacia abajo: M, N, Ñ, P, Q)
        hand_pointing_down = (f["mid_mcp_y"] > f["wrist_y"] + 0.15 * f["palm_size"])

        ext = [idx["extended"], mid["extended"], rng["extended"], pnk["extended"]]
        ext_count = sum(ext)

        # ------------------------------------------------------------------
        # 1. ORIENTACIÓN HACIA ABAJO (M, N, Ñ, P, Q)
        # ------------------------------------------------------------------
        if hand_pointing_down:
            if idx["pointing_down"] and mid["pointing_down"] and rng["pointing_down"] and not pnk["pointing_down"]:
                return "LETRA_M", 0.92
            if idx["pointing_down"] and mid["pointing_down"] and not rng["pointing_down"]:
                if motion_x_wrist > 0.35:
                    return "LETRA_Ñ", 0.90
                if f["d_index_middle_tip"] > 0.45:
                    return "LETRA_P", 0.86
                return "LETRA_N", 0.92
            if idx["pointing_down"] and not mid["pointing_down"]:
                return "LETRA_Q", 0.86

        # ------------------------------------------------------------------
        # 2. ORIENTACIÓN HORIZONTAL (G, H)
        # ------------------------------------------------------------------
        if idx["pointing_horiz"] and mid["pointing_horiz"] and rng["folded"] and pnk["folded"]:
            return "LETRA_H", 0.90
        if idx["pointing_horiz"] and mid["folded"] and rng["folded"] and pnk["folded"]:
            return "LETRA_G", 0.90

        # ------------------------------------------------------------------
        # 3. CUATRO DEDOS EXTENDIDOS (B)
        # ------------------------------------------------------------------
        if ext_count == 4:
            if f["thumb_crossed"] or not f["thumb_out"]:
                return "LETRA_B", 0.96
            return "LETRA_B", 0.88

        # ------------------------------------------------------------------
        # 4. TRES DEDOS EXTENDIDOS (F, W)
        # ------------------------------------------------------------------
        if ext_count == 3:
            # F: índice tocando pulgar; medio, anular y meñique arriba
            if (not idx["extended"]) and mid["extended"] and rng["extended"] and pnk["extended"]:
                if f["d_thumb_index_tip"] < 0.50:
                    return "LETRA_F", 0.94
                return "LETRA_F", 0.86
            # W: índice, medio y anular arriba; meñique plegado
            if idx["extended"] and mid["extended"] and rng["extended"] and not pnk["extended"]:
                return "LETRA_W", 0.94

        # ------------------------------------------------------------------
        # 5. DOS DEDOS EXTENDIDOS (V, U, R, K)
        # ------------------------------------------------------------------
        if ext_count == 2 and idx["extended"] and mid["extended"] and not rng["extended"] and not pnk["extended"]:
            # Detectar cruce de dedos para R
            mcp_order = f["index_mcp_x"] - f["middle_mcp_x"]
            tip_order = f["index_tip_x"] - f["middle_tip_x"]
            if mcp_order * tip_order < 0:
                return "LETRA_R", 0.92
            # K: pulgar visible entre índice y medio abiertos
            if f["d_index_middle_tip"] > 0.38:
                if f["thumb_upright_side"] and f["d_thumb_middle_tip"] < 1.15 and f["thumb_vec"][1] < -0.35:
                    return "LETRA_K", 0.86
                return "LETRA_V", 0.95
            # U: índice y medio juntos
            return "LETRA_U", 0.93

        # ------------------------------------------------------------------
        # 6. UN SOLO DEDO EXTENDIDO (L, D, Z, I, J, Y)
        # ------------------------------------------------------------------
        if ext_count == 1:
            # Solo meñique arriba -> Y, J o I
            if pnk["extended"]:
                if f["thumb_out"]:
                    return "LETRA_Y", 0.94
                if motion_x_pinky > 0.35 and motion_y_pinky > 0.30:
                    return "LETRA_J", 0.90
                return "LETRA_I", 0.94

            # Solo índice arriba -> L, Z o D
            if idx["extended"]:
                if motion_x_index > 0.45 and motion_y_index > 0.35:
                    return "LETRA_Z", 0.90
                if f["thumb_out"] and not f["thumb_crossed"]:
                    return "LETRA_L", 0.96
                if f["d_thumb_middle_tip"] < 0.55:
                    return "LETRA_D", 0.93
                return "LETRA_L" if f["thumb_out"] else "LETRA_D", 0.88

        # ------------------------------------------------------------------
        # 7. NINGÚN DEDO COMPLETAMENTE EXTENDIDO (O, C, X, A, S, E, T, M, N)
        # ------------------------------------------------------------------
        if ext_count == 0:
            # O: yemas del índice y medio tocando el pulgar formando círculo claro
            if f["d_thumb_index_tip"] < 0.42 and f["d_thumb_middle_tip"] < 0.52 and idx["d_tip"] > 0.85:
                return "LETRA_O", 0.95

            # C: todos curvados en arco con apertura visible entre pulgar e índice
            if (
                0.42 <= f["d_thumb_index_tip"] <= 1.20
                and idx["d_tip"] > 1.05
                and mid["d_tip"] > 1.05
                and idx["ang_pip"] > 95.0
                and mid["ang_pip"] > 95.0
            ):
                return "LETRA_C", 0.92

            # X: índice en gancho más elevado que los demás dedos cerrados
            if idx["d_tip"] > mid["d_tip"] * 1.25 and mid["folded"] and rng["folded"] and pnk["folded"]:
                return "LETRA_X", 0.90

            # A: puño cerrado con pulgar vertical apoyado al costado externo
            if f["thumb_upright_side"]:
                return "LETRA_A", 0.95

            # M / N / S / E / T con puño cerrado y pulgar hacia el centro/frente
            if idx["d_tip"] < 0.98 and mid["d_tip"] < 0.98:
                # E: los cuatro dedos flexionados dejando yemas ligeramente separadas de la palma
                if idx["ang_pip"] > 85.0 and mid["ang_pip"] > 85.0 and idx["d_tip"] > 0.78 and f["d_thumb_index_tip"] < 0.50:
                    return "LETRA_E", 0.86
                # T: pulgar entre índice y medio
                if f["d_thumb_index_tip"] < 0.36 and f["d_thumb_middle_tip"] < 0.42:
                    return "LETRA_T", 0.85
                return "LETRA_S", 0.92

            if f["thumb_out"]:
                return "LETRA_A", 0.90

            return "LETRA_S", 0.85

        return "BAJA_CONFIANZA", 0.0
