#!/bin/bash

echo "🔍 Verificando configuración de secrets en el servidor..."
echo ""

# 1. Verificar archivo en el servidor (fuera del contenedor)
echo "📁 1. Verificando archivo en el servidor:"
if [ -f "./secrets/AuthKey_YOUR_APPLE_KEY_ID.p8" ]; then
    echo "   ✅ Archivo encontrado en: ./secrets/AuthKey_YOUR_APPLE_KEY_ID.p8"
    echo "   📏 Tamaño: $(ls -lh ./secrets/AuthKey_YOUR_APPLE_KEY_ID.p8 | awk '{print $5}')"
    echo "   🔐 Permisos: $(ls -l ./secrets/AuthKey_YOUR_APPLE_KEY_ID.p8 | awk '{print $1}')"
else
    echo "   ❌ Archivo NO encontrado en: ./secrets/AuthKey_YOUR_APPLE_KEY_ID.p8"
    echo "   📍 Buscando en ubicaciones alternativas..."
    find . -name "AuthKey_YOUR_APPLE_KEY_ID.p8" 2>/dev/null | head -5
fi

echo ""

# 2. Verificar estructura de directorios
echo "📂 2. Estructura del directorio secrets:"
if [ -d "./secrets" ]; then
    echo "   ✅ Directorio secrets existe"
    echo "   📋 Contenido:"
    ls -la ./secrets/ | sed 's/^/      /'
else
    echo "   ❌ Directorio secrets NO existe"
fi

echo ""

# 3. Verificar si el contenedor está corriendo
echo "🐳 3. Verificando contenedor:"
if docker ps | grep -q apple-pay-api-prod; then
    echo "   ✅ Contenedor está corriendo"
    
    # 4. Verificar volúmenes montados
    echo ""
    echo "💾 4. Volúmenes montados en el contenedor:"
    docker inspect apple-pay-api-prod | jq -r '.[0].Mounts[] | select(.Destination == "/app/secrets") | "   Source (servidor): \(.Source)\n   Destination (contenedor): \(.Destination)\n   Mode: \(.Mode)"'
    
    # 5. Verificar archivo dentro del contenedor
    echo ""
    echo "🔍 5. Verificando archivo DENTRO del contenedor:"
    if docker exec apple-pay-api-prod test -f /app/secrets/AuthKey_YOUR_APPLE_KEY_ID.p8 2>/dev/null; then
        echo "   ✅ Archivo encontrado dentro del contenedor"
        echo "   📏 Tamaño dentro del contenedor:"
        docker exec apple-pay-api-prod ls -lh /app/secrets/AuthKey_YOUR_APPLE_KEY_ID.p8 | sed 's/^/      /'
    else
        echo "   ❌ Archivo NO encontrado dentro del contenedor"
        echo ""
        echo "   📋 Contenido de /app/secrets dentro del contenedor:"
        docker exec apple-pay-api-prod ls -la /app/secrets/ 2>/dev/null | sed 's/^/      /' || echo "      (No se puede acceder al directorio)"
    fi
else
    echo "   ⚠️  Contenedor NO está corriendo"
    echo "   💡 Ejecuta primero: docker-compose -f docker-deployment.yaml up -d"
fi

echo ""
echo "📝 6. Recomendaciones:"
echo ""
if [ ! -f "./secrets/AuthKey_YOUR_APPLE_KEY_ID.p8" ]; then
    echo "   ❌ El archivo NO existe en el servidor"
    echo "   🔧 Acción: Copia el archivo AuthKey_YOUR_APPLE_KEY_ID.p8 al directorio ./secrets/"
else
    if docker ps | grep -q apple-pay-api-prod; then
        if docker exec apple-pay-api-prod test -f /app/secrets/AuthKey_YOUR_APPLE_KEY_ID.p8 2>/dev/null; then
            echo "   ✅ Todo está configurado correctamente"
        else
            echo "   ⚠️  El archivo existe en el servidor pero NO en el contenedor"
            echo "   🔧 Acción: Verifica que tu docker-deployment.yaml tenga:"
            echo "      volumes:"
            echo "        - ./secrets:/app/secrets:ro"
            echo ""
            echo "   🔄 Luego reinicia: docker-compose -f docker-deployment.yaml restart"
        fi
    fi
fi

