import unittest

from app.services.prediction_smoother import PredictionSmoother


class PredictionSmootherTest(unittest.TestCase):
    def test_sin_mayoria_no_entrega_etiqueta(self):
        smoother = PredictionSmoother(window_size=5)

        self.assertIsNone(smoother.update("HOLA", 0.9))
        self.assertIsNone(smoother.update("HOLA", 0.9))

    def test_entrega_la_etiqueta_al_alcanzar_la_mayoria(self):
        smoother = PredictionSmoother(window_size=5)
        smoother.update("HOLA", 0.8)
        smoother.update("HOLA", 0.9)

        label, confidence = smoother.update("HOLA", 1.0)

        self.assertEqual(label, "HOLA")
        self.assertAlmostEqual(confidence, 0.9)

    def test_un_frame_suelto_no_cambia_la_etiqueta(self):
        smoother = PredictionSmoother(window_size=5)
        for _ in range(5):
            smoother.update("GRACIAS", 0.9)

        label, _ = smoother.update("ADIOS", 0.99)

        self.assertEqual(label, "GRACIAS")

    def test_la_confianza_solo_promedia_los_votos_de_la_ganadora(self):
        smoother = PredictionSmoother(window_size=5)
        smoother.update("BIEN", 0.6)
        smoother.update("MAL", 0.1)
        smoother.update("BIEN", 0.8)

        label, confidence = smoother.update("BIEN", 1.0)

        self.assertEqual(label, "BIEN")
        self.assertAlmostEqual(confidence, 0.8)

    def test_cambia_de_etiqueta_cuando_la_nueva_gana_la_ventana(self):
        smoother = PredictionSmoother(window_size=5)
        for _ in range(5):
            smoother.update("HOLA", 0.9)

        results = [smoother.update("ADIOS", 0.9) for _ in range(3)]

        self.assertEqual(results[0][0], "HOLA")
        self.assertEqual(results[1][0], "HOLA")
        self.assertEqual(results[2][0], "ADIOS")

    def test_empate_entre_varias_clases_no_entrega_etiqueta(self):
        smoother = PredictionSmoother(window_size=4)
        smoother.update("QUE", 0.9)
        smoother.update("QUIEN", 0.9)
        smoother.update("QUE", 0.9)

        self.assertIsNone(smoother.update("QUIEN", 0.9))

    def test_reset_olvida_el_historial(self):
        smoother = PredictionSmoother(window_size=3)
        smoother.update("YO", 0.9)
        smoother.update("YO", 0.9)

        smoother.reset()

        self.assertIsNone(smoother.update("TU", 0.9))

    def test_ventana_de_uno_devuelve_la_inferencia_tal_cual(self):
        smoother = PredictionSmoother(window_size=1)

        self.assertEqual(smoother.update("LETRA_A", 0.75), ("LETRA_A", 0.75))
        self.assertEqual(smoother.update("LETRA_B", 0.5), ("LETRA_B", 0.5))

    def test_ventana_invalida_se_trata_como_uno(self):
        smoother = PredictionSmoother(window_size=0)

        self.assertEqual(smoother.window_size, 1)
        self.assertEqual(smoother.update("SORDO", 0.9), ("SORDO", 0.9))


if __name__ == "__main__":
    unittest.main()
