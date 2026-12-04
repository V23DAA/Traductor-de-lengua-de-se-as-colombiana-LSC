# Ficha del modelo

Describe la red neuronal que reconoce las señas: qué recibe, cómo está construida, cómo
se usa en tiempo real, cuánto tarda y qué limitaciones tiene. Los datos de arquitectura se leyeron del
propio archivo `best_hybrid_model.keras` (su `config.json`) y el conteo de parámetros se
confirmó con `model.count_params()`.

## Qué resuelve

Clasifica una secuencia corta de movimiento en una de **55 señas** de la Lengua de Señas
Colombiana: las 27 letras del abecedario y 28 palabras o expresiones de uso frecuente.
No trabaja sobre la imagen, sino sobre la posición del cuerpo y de las manos que
MediaPipe Holistic extrae de cada cuadro.

## Entrada

Un tensor de forma `(1, 30, 258)`: 30 cuadros consecutivos, cada uno con 258 valores.

| Bloque | Puntos | Valores por punto | Total |
|---|---|---|---|
| Pose (cuerpo) | 33 | x, y, z, visibilidad | 132 |
| Mano izquierda | 21 | x, y, z | 63 |
| Mano derecha | 21 | x, y, z | 63 |
| | | | **258** |

Si una mano no aparece en el cuadro, su bloque se rellena con ceros. Antes de entrar a
la red, cada cuadro se normaliza con el `StandardScaler` guardado en `hybrid_scaler.save`,
que es el mismo que se ajustó durante el entrenamiento.

## Arquitectura

Modelo funcional de Keras llamado `HybridSignModel`. Se le dice híbrido porque combina
convoluciones, que detectan patrones locales entre cuadros vecinos, con capas LSTM
bidireccionales, que leen la secuencia completa hacia adelante y hacia atrás.

| # | Capa | Configuración | Salida | Parámetros |
|---|---|---|---|---|
| 1 | Conv1D | 256 filtros, kernel 5, ReLU, `same` | (30, 256) | 330.496 |
| 2 | BatchNormalization | | (30, 256) | 1.024 |
| 3 | Dropout | 0,2 | (30, 256) | 0 |
| 4 | Conv1D | 128 filtros, kernel 3, ReLU, `same` | (30, 128) | 98.432 |
| 5 | BatchNormalization | | (30, 128) | 512 |
| 6 | Dropout | 0,2 | (30, 128) | 0 |
| 7 | LSTM bidireccional | 128 unidades por sentido, devuelve la secuencia | (30, 256) | 263.168 |
| 8 | LSTM bidireccional | 64 unidades por sentido, devuelve el último estado | (128) | 164.352 |
| 9 | BatchNormalization | | (128) | 512 |
| 10 | Dense | 256, ReLU | (256) | 33.024 |
| 11 | Dropout | 0,5 | (256) | 0 |
| 12 | Dense | 128, ReLU | (128) | 32.896 |
| 13 | Dropout | 0,4 | (128) | 0 |
| 14 | Dense | 55, softmax | (55) | 7.095 |
| | | | **Total** | **931.511** |

De esos parámetros, 930.487 se entrenan; los 1.024 restantes son las medias y varianzas
móviles de las capas de normalización. Las dos LSTM usan además dropout de 0,3 en la
entrada y de 0,2 en el estado recurrente.

## Entrenamiento

Lo que consta en el archivo del modelo en uso (`trained_models/NewModel/`):

- Optimizador Adam, con tasa de aprendizaje de 0,0005 en el momento de guardar.
- Función de pérdida `sparse_categorical_crossentropy` y métrica de exactitud.
- Guardado el 28 de octubre de 2026 con Keras 3.13.2.

La única curva de entrenamiento que hay en el repositorio pertenece a la versión
anterior (`trained_models/model/`, de noviembre de 2025), que tiene la misma arquitectura:

![Curva de entrenamiento de la versión anterior](../api/src/services/sign-recognition-python/trained_models/model/hybrid_training_history.png)

En esa gráfica el entrenamiento dura unas 104 épocas y la exactitud de validación se
estabiliza cerca de 0,96, mientras la de entrenamiento sigue subiendo hasta 0,99. La
pérdida de validación se queda alrededor de 0,27 y la de entrenamiento baja hasta 0,04:
hay un sobreajuste leve, que es el que buscan contener las capas de dropout.

## Clases

- **Letras (27):** de la A a la Z, más la Ñ. Aparecen con el prefijo `LETRA_`.
- **Palabras y expresiones (28):** ADIOS, BIEN, BIENVENIDO, BUENAS NOCHES, BUENAS TARDES,
  BUENOS DIAS, COMO, COMO ESTAS, CUAL, CUANDO, CUANTO, DONDE, EL, ELLA, GRACIAS, HOLA,
  MAL, NOSOTROS, PERDON, PERMISO, PORFAVOR, QUE, QUIEN, SORDO, TU, USTED, USTEDES, YO.

La lista completa, con el índice de cada clase, está en `hybrid_vocabulary.json`.

## Uso en tiempo real

1. Cada cuadro de la cámara con al menos una mano visible se convierte en un vector de
   258 valores y entra a una ventana deslizante de 30 cuadros.
2. Con la ventana llena, la red se ejecuta **en cada cuadro nuevo** y entrega la clase
   de mayor probabilidad junto con esa probabilidad.
3. Las últimas inferencias votan: solo se entrega una seña cuando una misma clase reúne
   más de la mitad de los votos (`SMOOTHING_WINDOW`, 7 por defecto, es decir 4 de 7).
   Así un cuadro mal clasificado no cambia la palabra y, al pasar de una seña a otra,
   la etiqueta no salta de clase en clase. Mientras no hay mayoría se informa
   `BAJA_CONFIANZA`.
4. La confianza que se muestra es el promedio de los votos de la seña ganadora. Si queda
   por debajo de `CONFIDENCE_THRESHOLD` (0,7 por defecto), también se informa
   `BAJA_CONFIANZA` en lugar de la seña.
5. Si las manos desaparecen durante más de 5 cuadros, la ventana y los votos se vacían y
   hay que volver a llenarlos antes de la siguiente predicción.

### Tiempo de inferencia

La red se ejecuta por cada cuadro, así que su tiempo limita los cuadros por segundo de
todo el sistema. Se midió con `scripts/benchmark_inference.py` sobre 200 secuencias, en
un Intel Core i7-10710U sin GPU:

| Camino | Media | Mediana | p95 |
|---|---|---|---|
| Anterior: escalado cuadro a cuadro + `model.predict` | 95,9 ms | 91,8 ms | 117,3 ms |
| Actual: escalado en una llamada + grafo compilado | 12,3 ms | 10,7 ms | 21,0 ms |

Son 8,6 veces menos tiempo sobre la mediana. La mejora viene de dos cambios: el
`StandardScaler` se aplica una vez a los 30 cuadros en lugar de 30 veces, y la red se
llama a través de un `tf.function` de firma fija en vez de `model.predict`, que está
pensado para lotes grandes. El resultado no cambia: las 200 secuencias dieron la misma
clase y la misma confianza por los dos caminos.

Los comandos para repetir la medición y las pruebas del voto están en el
[README del microservicio](../api/src/services/sign-recognition-python/README.md).

## Limitaciones conocidas

- **No hay clase de reposo.** La red siempre reparte la probabilidad entre las 55 señas,
  de modo que una postura que no es una seña puede salir con confianza alta. En las
  pruebas, una mano apoyada en el mentón se clasificó como PERMISO con 99 %.
- **Las métricas no se pueden reproducir desde el repositorio.** No están el conjunto de
  datos ni el código de entrenamiento, y del modelo en uso no hay curva ni métricas por
  clase. Falta una matriz de confusión para saber qué señas se confunden entre sí.
- **Ventana fija de 30 cuadros.** Una seña hecha mucho más lento o más rápido que en el
  entrenamiento ocupa una porción distinta de la ventana y puede reconocerse peor.
- **El voto añade un retraso corto.** Una seña nueva tiene que reunir 4 de las últimas 7
  inferencias antes de aparecer; con `SMOOTHING_WINDOW=1` el voto se desactiva.

## Referencias

- Hochreiter, S. y Schmidhuber, J. (1997). Long short-term memory. *Neural Computation*,
  9(8), 1735-1780.
- Schuster, M. y Paliwal, K. K. (1997). Bidirectional recurrent neural networks. *IEEE
  Transactions on Signal Processing*, 45(11), 2673-2681.
- Srivastava, N., Hinton, G., Krizhevsky, A., Sutskever, I. y Salakhutdinov, R. (2014).
  Dropout: a simple way to prevent neural networks from overfitting. *Journal of Machine
  Learning Research*, 15, 1929-1958.
- Ioffe, S. y Szegedy, C. (2015). Batch normalization: accelerating deep network training
  by reducing internal covariate shift. *Proceedings of the 32nd International Conference
  on Machine Learning*.
- Kingma, D. P. y Ba, J. (2015). Adam: a method for stochastic optimization.
  *International Conference on Learning Representations*.
- Lugaresi, C. y otros (2019). MediaPipe: a framework for building perception pipelines.
  arXiv:1906.08172.
- Google Research (2020). MediaPipe Holistic: simultaneous face, hand and pose prediction,
  on device. https://research.google/blog/mediapipe-holistic-simultaneous-face-hand-and-pose-prediction-on-device/
- Documentación de Keras: https://keras.io/api/
