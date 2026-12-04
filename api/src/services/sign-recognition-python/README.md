# Microservicio Python para traducción de lengua de señas a lenguaje natural

Servicio FastAPI que usa MediaPipe Holistic para extraer landmarks y un modelo
híbrido (Keras) para reconocer señas. Envía video y predicciones al frontend por
WebSocket.

## Requisitos

- Python 3.12 (recomendado usar `uv` para gestionarlo)
- Cámara local del dispositivo

## Instalación

```bash
cd api/src/services/sign-recognition-python

uv python install 3.12
uv venv --python 3.12 env
source env/bin/activate
uv pip install -r requirements.txt
```

## Configuración

Copiar `.env.example` a `.env` y ajustar los valores:

```env
NODE_API_URL=http://127.0.0.1:3000
CAMERA_INDEX=0
CONFIDENCE_THRESHOLD=0.7
SMOOTHING_WINDOW=7
```

`CAMERA_INDEX` indica el índice de la cámara local del dispositivo. El servicio
solo utiliza esa cámara.

`SMOOTHING_WINDOW` es la cantidad de inferencias que votan antes de entregar una
seña: solo se informa la clase que reúne más de la mitad de los votos. Con `1` se
desactiva y cada inferencia se entrega tal cual.

## Modelo

El servicio usa `trained_models/NewModel/best_hybrid_model.keras` junto con
`trained_models/NewModel/hybrid_scaler.save` y
`trained_models/NewModel/hybrid_vocabulary.json`.

- Entrada: `(1, 30, 258)` — secuencia de 30 frames con pose (132) + mano
  izquierda (63) + mano derecha (63).
- Salida: 55 clases de señas.
- Los landmarks de pose y manos se dibujan sobre el video antes de enviarlo al
  frontend.

La arquitectura capa por capa, las clases y las limitaciones están en la
[ficha del modelo](../../../../docs/modelo.md).

## Ejecución

```bash
source env/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Apagar el servidor:

```bash
ctrl + c
```

## Pruebas y medición

```bash
python -m unittest discover -s tests -v    # pruebas del voto por mayoría
python -m scripts.benchmark_inference      # tiempo de inferencia sobre el modelo real
```

La medición compara la inferencia anterior (escalado frame a frame +
`model.predict`) con la actual (escalado en una llamada + grafo compilado) y
comprueba que ambas entregan la misma clase y la misma confianza.

## Endpoints principales

- `GET /health` — estado del servicio, cámara y modelo.
- `GET /api/vocabulary` — clases reconocidas por el modelo.
- `WS /ws/video` — frames JPEG en base64 (con landmarks dibujados) +
  `prediction` + `confidence`.
- `WS /ws/control` — comandos `get_status`, `reset_classifier`,
  `start_session`, `stop_session`.

## Integración con Node.js (Hito 2)

Python no accede a PostgreSQL. Toda la persistencia la hace Node.js por HTTP:

- `POST /api/sessions` — crea una sesión con `end_time: null`.
- `POST /api/sessions/:id/end` — actualiza `end_time`.
- `POST /api/translations` — guarda la traducción, la envía al ESP32 y emite
  `new_translation` por Socket.IO.
- `GET /api/calibration` — al arrancar se aplica su `confidenceThreshold`.

El comando WS `start_session` y `POST /api/sessions/start` crean la sesión en
Node y guardan su id en el estado compartido. `stop_session` finaliza la sesión
en Node y limpia el estado local.

Si Node está caído, el servicio sigue emitiendo video y predicciones; los
envíos fallidos solo se registran en el log. Al volver Node, las nuevas
sesiones/traducciones se persisten normalmente.

