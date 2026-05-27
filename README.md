# EK Biometría Facial API

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-009688?logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Enabled-2496ED?logo=docker&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-Ready-326CE5?logo=kubernetes&logoColor=white)

API REST construida en Python para validar recibos de Apple, consultar el estado de suscripciones y centralizar la verificacion del ciclo de vida de compras in-app.
Integra App Store Server API (StoreKit 2) y fallback a `verifyReceipt` (legacy) para cubrir escenarios de compatibilidad.

## 🚀 Stack

- Python 3.11
- FastAPI
- Uvicorn / Gunicorn
- Pydantic + pydantic-settings
- httpx
- PyJWT + cryptography
- Docker + Docker Compose
- Pytest + pytest-asyncio

## ✨ Caracteristicas

- Verificacion de suscripciones Apple por `transaction_id`
- Consulta de estado por `original_transaction_id`
- Fallback automatico a `verifyReceipt` para extraer datos de suscripcion
- Validacion de `bundle_id` para asegurar que la transaccion pertenezca a la app
- Soporte para ambientes `sandbox` y `production`
- Documentacion automatica con Swagger y ReDoc
- Tests base para endpoints principales

## 📋 Requisitos previos

- Python 3.11+
- pip 23+
- Docker 24+ (opcional, recomendado)
- Docker Compose v2 (opcional)
- Clave privada Apple `.p8` con acceso a App Store Server API

## ⚙️ Variables de entorno

| Variable | Descripcion | Requerida |
| --- | --- | --- |
| `APP_NAME` | Nombre de la API en metadata de FastAPI | Opcional |
| `APP_VERSION` | Version de la API | Opcional |
| `DEBUG` | Activa modo debug/reload | Opcional |
| `HOST` | Host de ejecucion | Opcional |
| `PORT` | Puerto HTTP | Opcional |
| `LOG_LEVEL` | Nivel de logs (`INFO`, `DEBUG`, etc.) | Opcional |
| `APPLE_KEY_ID` | Key ID del certificado para JWT App Store | Si |
| `APPLE_ISSUER_ID` | Issuer ID de App Store Connect | Si |
| `APPLE_BUNDLE_ID` | Bundle ID de la app iOS | Si |
| `APPLE_ENVIRONMENT` | Entorno Apple (`sandbox` o `production`) | Si |
| `APPLE_PRIVATE_KEY_PATH` | Ruta al archivo `.p8` dentro del runtime | Si |
| `APPLE_SHARED_SECRET` | Shared secret para `verifyReceipt` (legacy) | Recomendado |
| `APPLE_STORE_URL` | URL `verifyReceipt` de produccion | Opcional |
| `APPLE_SANDBOX_URL` | URL `verifyReceipt` de sandbox | Opcional |
| `DATABASE_URL` | URL de base de datos para persistencia futura | Opcional |

## 🛠️ Instalacion y uso local

```bash
# 1) Clonar repositorio
git clone <URL_DEL_REPOSITORIO>
cd eureka-apple-pay

# 2) Crear archivo de entorno
cp .env.example .env
```

Edita `.env` con tus credenciales reales de Apple (no las subas al repositorio).

```bash
# 3) Crear entorno virtual
python -m venv .venv

# 4) Activar entorno virtual
# Linux/Mac
source .venv/bin/activate
# Windows PowerShell
.venv\Scripts\Activate.ps1

# 5) Instalar dependencias
pip install -r requirements.txt

# 6) Levantar API
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Accesos locales:
- Swagger: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Health: `http://localhost:8000/health`

## 🐳 Docker

```bash
# Levantar con docker compose
docker compose up --build

# Segundo plano
docker compose up -d --build

# Ver logs
docker compose logs -f

# Detener
docker compose down
```

## ☸️ Despliegue en Kubernetes

El servicio esta preparado para correr en contenedores y escalar horizontalmente en Kubernetes.
Se recomienda desplegar con HPA (Horizontal Pod Autoscaler), probes de salud (`/health`) y configuracion por `ConfigMap`/`Secret` para separar credenciales del codigo.

## 📡 Endpoints principales

| Metodo | Ruta | Descripcion |
| --- | --- | --- |
| `GET` | `/` | Health base con estado y version |
| `GET` | `/health` | Health global de la API |
| `POST` | `/api/subscriptions/verify-apple` | Verifica suscripcion con `transaction_id` y opcional `receipt_data` |
| `GET` | `/api/subscriptions/status/{original_transaction_id}` | Consulta estado de suscripcion por ID original |
| `POST` | `/api/subscriptions/status` | Consulta estado enviando `original_transaction_id` en body |

## 📁 Estructura del proyecto

```text
apple-pay-api/
├── app/
│   ├── main.py                      # App FastAPI y middlewares
│   ├── config.py                    # Settings y variables de entorno
│   ├── routes/
│   │   └── apple_subscriptions.py   # Endpoints de suscripciones Apple
│   ├── schemas/
│   │   ├── apple_subscription.py    # Modelos de request/response
│   │   └── subscription.py          # Modelo de health check
│   ├── services/
│   │   ├── apple_jwt.py             # Generacion JWT para Apple
│   │   └── apple_store_client.py    # Cliente App Store Server API
│   ├── utils/
│   │   └── apple_errors.py          # Manejo de errores Apple
│   └── tests/                       # Tests con pytest
├── examples/                        # Requests y payloads de ejemplo
├── secrets/                         # Directorio para llaves locales (no versionar llaves reales)
├── logs/                            # Logs locales
├── .env.example                     # Plantilla de variables de entorno
├── docker-compose.yml               # Orquestacion local
├── Dockerfile                       # Imagen de la aplicacion
└── requirements.txt                 # Dependencias Python
```
