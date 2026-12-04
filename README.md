# Traductor de Lengua de Señas Colombiana (LSC)

Sistema de inteligencia artificial para traducir lengua de señas colombiana a texto en tiempo real.

Este proyecto es un sistema de traducción de Lengua de Señas Colombiana (LSC) a lenguaje natural. Utilizando modelos de IA para reconocer señas a partir de video en tiempo real y convertirlas a texto. El objetivo es facilitar la comunicación entre personas sordas y oyentes, promoviendo la accesibilidad y la inclusión.

## Integrantes

| Nombre | Código |
|---|---|
| Víctor Danilo Álvarez Álvarez | 0191985 |
| Jhonatan David Quiroga Pérez | 0191957 |
| Cristian Eduardo Peñaloza Granados | 0191986 |

## Modelo

La red recibe secuencias de 30 cuadros con 258 valores de pose y manos, y las clasifica en 55 señas (27 letras y 28 palabras). Combina dos capas Conv1D con dos LSTM bidireccionales y suma 931.511 parámetros. La arquitectura capa por capa, las clases y las limitaciones están en la [ficha del modelo](docs/modelo.md).

## Tecnologías usadas

* **Frontend:** React, Vite, React Router DOM, Socket.IO Client, Lucide React
* **Backend:** Node.js, Express, Socket.IO, Nodemon, Sequelize, PostgreSQL, Axios, WS
* **Reconocimiento de Señas:** Python, FastAPI, TensorFlow, MediaPipe, OpenCV, NumPy, Scikit-learn, Uvicorn

## Como arrancar el proyecto:

### Backend (Node.js)

1. **Instalar dependencias:**
 ```bash
 cd api
 npm install
 ```
2. **Configurar base de datos:** Crea en PostgreSQL una base de datos llamada `TraductionSigns`; las tablas se crean solas al iniciar el servidor. Luego copia `api/.env.example` como `api/.env` y completa el usuario y la contraseña de tu PostgreSQL.
3. **Iniciar el servidor:**
 ```bash
 cd api
 npm run dev
 ```

### Frontend (React)

1. **Instalar dependencias:**
 ```bash
 cd Frontend
 npm install
 ```
2. **Iniciar el servidor de desarrollo:**
 ```bash
 cd Frontend
 npm run dev
 ```

### Microservicio Python (Reconocimiento de Señas)

1. **Instalar dependencias:**
 ```bash
 cd api/src/services/sign-recognition-python
 uv python install 3.12 # Si usas uv, o tu gestor de versiones de Python
 uv venv --python 3.12 env # O tu comando para crear entorno virtual
 source env/bin/activate # En Windows: env\Scripts\activate
 uv pip install -r requirements.txt
 ```
2. **Configurar variables de entorno:** Copia `.env.example` a `.env` y ajusta los valores.
3. **Iniciar el microservicio:**
 ```bash
 cd api/src/services/sign-recognition-python
 source env/bin/activate # En Windows: env\Scripts\activate
 python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
 ```

Con los tres servicios en marcha, abre `http://localhost:5173` en el navegador.

## Estructura del proyecto

```
.
├── Frontend/
│ ├── public/
│ ├── src/
│ │ ├── assets/
│ │ ├── components/
│ │ ├── context/
│ │ ├── pages/
│ │ ├── App.css
│ │ ├── App.jsx
│ │ ├── index.css
│ │ └── main.jsx
│ ├── eslint.config.js
│ ├── index.html
│ ├── package.json
│ ├── vite.config.js
│ └── README.md
├── api/
│ ├── src/
│ │ ├── controllers/
│ │ ├── models/
│ │ └── services/
│ │   └── sign-recognition-python/
│ │     ├── app/
│ │     │ ├── models/
│ │     │ ├── services/
│ │     │ ├── utils/
│ │     │ └── main.py
│ │     ├── trained_models/
│ │     ├── .env.example
│ │     ├── requirements.txt
│ │     └── README.md
│ ├── .env.example
│ ├── app.js
│ ├── database.js
│ ├── index.js
│ ├── routes.js
│ └── package.json
├── docs/
│ └── modelo.md
├── .gitignore
└── README.md
```

## Conceptos clave

* **Frontend (React):** Maneja la interfaz de usuario, la conexión a los WebSockets para recibir video y predicciones, y la visualización de la traducción. Se encuentra en el directorio `Frontend/`.
* **Backend (Node.js):** Actúa como orquestador principal, gestionando la comunicación entre el frontend y el microservicio de Python, y la persistencia de datos en PostgreSQL. Se encuentra en el directorio `api/`.
* **Microservicio Python (FastAPI):** Implementa el modelo de reconocimiento de señas utilizando MediaPipe y TensorFlow. Procesa el video en tiempo real y envía las predicciones al backend Node.js y al frontend a través de WebSockets. Se encuentra en `api/src/services/sign-recognition-python/`.
* **WebSockets:** Se utilizan para la comunicación en tiempo real entre el frontend y el microservicio Python (`/ws/video`, `/ws/control`) y entre el backend Node.js y el frontend (Socket.IO).
