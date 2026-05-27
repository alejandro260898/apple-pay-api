#!/bin/bash

# Script de inicialización para Apple Pay API
# Este script se ejecuta al iniciar el contenedor

set -e

echo "🚀 Iniciando Apple Pay API..."

# Función para mostrar mensajes con timestamp
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1"
}

# Verificar que Python esté disponible
log "🐍 Verificando Python..."
python --version

# Verificar que las dependencias estén instaladas
log "📦 Verificando dependencias..."
python -c "import fastapi, uvicorn, pydantic; print('✅ Dependencias principales disponibles')"

# Crear directorios necesarios si no existen
mkdir -p /app/logs /app/secrets

# Verificar que el directorio de secrets existe y tiene permisos correctos
if [ -d "/app/secrets" ]; then
    log "✅ Directorio de secrets encontrado: /app/secrets"
    # Verificar si el archivo de clave privada existe (si el volumen está montado)
    if [ -f "${APPLE_PRIVATE_KEY_PATH:-/app/secrets/AuthKey_YOUR_APPLE_KEY_ID.p8}" ]; then
        log "✅ Archivo de clave privada encontrado"
    else
        log "⚠️  ADVERTENCIA: Archivo de clave privada no encontrado en ${APPLE_PRIVATE_KEY_PATH:-/app/secrets/AuthKey_YOUR_APPLE_KEY_ID.p8}"
        log "⚠️  Asegúrate de montar el volumen con el archivo .p8 en docker-compose"
    fi
else
    log "⚠️  Directorio de secrets no encontrado, creándolo..."
    mkdir -p /app/secrets
fi

# Configurar variables de entorno por defecto si no están definidas
export HOST=${HOST:-0.0.0.0}
export PORT=${PORT:-8000}
export DEBUG=${DEBUG:-false}
export LOG_LEVEL=${LOG_LEVEL:-info}

log "⚙️  Configuración:"
log "   - Host: $HOST"
log "   - Puerto: $PORT"
log "   - Debug: $DEBUG"
log "   - Log Level: $LOG_LEVEL"

# Verificar conectividad con Apple (opcional)
log "🌐 Verificando conectividad..."
if curl -s --connect-timeout 5 https://buy.itunes.apple.com > /dev/null; then
    log "✅ Conectividad con Apple Store Server: OK"
else
    log "⚠️  Advertencia: No se puede conectar con Apple Store Server"
fi

# Ejecutar tests básicos si está en modo debug
if [ "$DEBUG" = "true" ]; then
    log "🧪 Ejecutando tests básicos..."
    python -c "
import sys
sys.path.insert(0, '/app')
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
response = client.get('/health')
if response.status_code == 200:
    print('✅ Test de salud: OK')
else:
    print('❌ Test de salud: FALLO')
    sys.exit(1)
"
fi

# Mostrar información de la API
log "📚 Apple Pay API configurada:"
log "   - Documentación: http://$HOST:$PORT/docs"
log "   - ReDoc: http://$HOST:$PORT/redoc"
log "   - Health Check: http://$HOST:$PORT/health"

# Iniciar la aplicación
log "🚀 Iniciando servidor..."
exec "$@"


