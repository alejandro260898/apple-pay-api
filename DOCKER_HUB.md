# Guía para Compilar y Subir a Docker Hub

Esta guía te ayudará a compilar la imagen Docker y subirla a Docker Hub para facilitar el despliegue.

## 📋 Prerrequisitos

1. Tener Docker instalado y funcionando
2. Tener cuenta en Docker Hub (https://hub.docker.com)
3. Haber iniciado sesión en Docker Hub desde la terminal

## 🔐 Autenticación en Docker Hub

Primero, inicia sesión en Docker Hub desde tu terminal:

```bash
docker login
```

Ingresa tu usuario y contraseña de Docker Hub cuando se te solicite.

## 🏷️ Preparar el Tag de la Imagen

Antes de construir la imagen, necesitas decidir el nombre y tag. El formato es:

```
docker-hub-username/nombre-imagen:tag
```

**Ejemplo:**
```bash
# Reemplaza 'tu-usuario' con tu nombre de usuario de Docker Hub
# Reemplaza 'eureka-apple-pay' con el nombre que quieras para tu imagen
# El tag puede ser 'latest', 'v1.0.0', etc.
export DOCKER_USERNAME="tu-usuario"
export IMAGE_NAME="eureka-apple-pay"
export IMAGE_TAG="latest"
```

## 🔨 Compilar la Imagen

### Opción 1: Usando Docker directamente

```bash
# Construir la imagen
docker build -t $DOCKER_USERNAME/$IMAGE_NAME:$IMAGE_TAG .

# O con valores directos:
docker build -t tu-usuario/eureka-apple-pay:latest .
```

### Opción 2: Usando Docker Compose (para pruebas locales primero)

```bash
# Construir usando docker-compose (solo para verificar)
docker-compose build

# Si todo está bien, construir con tag para Docker Hub
docker build -t $DOCKER_USERNAME/$IMAGE_NAME:$IMAGE_TAG .
```

## ✅ Verificar la Imagen

Antes de subir, verifica que la imagen se creó correctamente:

```bash
# Listar imágenes locales
docker images | grep eureka-apple-pay

# Probar la imagen localmente
docker run -p 8000:8000 tu-usuario/eureka-apple-pay:latest
```

## 🚀 Subir a Docker Hub

### Subir la imagen principal

```bash
docker push $DOCKER_USERNAME/$IMAGE_NAME:$IMAGE_TAG

# O con valores directos:
docker push tu-usuario/eureka-apple-pay:latest
```

### Subir múltiples tags

Si quieres crear diferentes versiones:

```bash
# Tag para versión específica
docker tag $DOCKER_USERNAME/$IMAGE_NAME:$IMAGE_TAG $DOCKER_USERNAME/$IMAGE_NAME:v1.0.0
docker push $DOCKER_USERNAME/$IMAGE_NAME:v1.0.0

# Tag para latest
docker tag $DOCKER_USERNAME/$IMAGE_NAME:$IMAGE_TAG $DOCKER_USERNAME/$IMAGE_NAME:latest
docker push $DOCKER_USERNAME/$IMAGE_NAME:latest
```

## 📦 Script Completo (Todo en Uno)

Crea un script `build-and-push.sh` (Linux/Mac) o `build-and-push.ps1` (Windows):

### Para Linux/Mac (build-and-push.sh):

```bash
#!/bin/bash

# Configuración
DOCKER_USERNAME="tu-usuario"
IMAGE_NAME="eureka-apple-pay"
IMAGE_TAG="latest"

echo "🔐 Iniciando sesión en Docker Hub..."
docker login

echo "🔨 Construyendo imagen..."
docker build -t $DOCKER_USERNAME/$IMAGE_NAME:$IMAGE_TAG .

echo "✅ Verificando imagen..."
docker images | grep $IMAGE_NAME

echo "🚀 Subiendo a Docker Hub..."
docker push $DOCKER_USERNAME/$IMAGE_NAME:$IMAGE_TAG

echo "✅ ¡Imagen subida exitosamente!"
echo "📍 URL: https://hub.docker.com/r/$DOCKER_USERNAME/$IMAGE_NAME"
```

Hacer ejecutable:
```bash
chmod +x build-and-push.sh
./build-and-push.sh
```

### Para Windows PowerShell (build-and-push.ps1):

```powershell
# Configuración
$DOCKER_USERNAME = "tu-usuario"
$IMAGE_NAME = "eureka-apple-pay"
$IMAGE_TAG = "latest"

Write-Host "🔐 Iniciando sesión en Docker Hub..." -ForegroundColor Green
docker login

Write-Host "🔨 Construyendo imagen..." -ForegroundColor Cyan
docker build -t "${DOCKER_USERNAME}/${IMAGE_NAME}:${IMAGE_TAG}" .

Write-Host "✅ Verificando imagen..." -ForegroundColor Yellow
docker images | Select-String $IMAGE_NAME

Write-Host "🚀 Subiendo a Docker Hub..." -ForegroundColor Green
docker push "${DOCKER_USERNAME}/${IMAGE_NAME}:${IMAGE_TAG}"

Write-Host "✅ ¡Imagen subida exitosamente!" -ForegroundColor Green
Write-Host "📍 URL: https://hub.docker.com/r/$DOCKER_USERNAME/$IMAGE_NAME" -ForegroundColor Cyan
```

Ejecutar:
```powershell
.\build-and-push.ps1
```

## 🌐 Usar la Imagen desde Docker Hub

Una vez subida, puedes usar tu imagen en cualquier servidor:

```bash
# Descargar y ejecutar
docker run -d \
  -p 8000:8000 \
  -e APPLE_KEY_ID=YOUR_APPLE_KEY_ID \
  -e APPLE_ISSUER_ID=YOUR_APPLE_ISSUER_ID \
  -e APPLE_BUNDLE_ID=com.yourcompany.yourapp \
  -e APPLE_ENVIRONMENT=sandbox \
  -v $(pwd)/secrets:/app/secrets:ro \
  --name apple-pay-api \
  tu-usuario/eureka-apple-pay:latest
```

O con docker-compose:

```yaml
services:
  apple-pay-api:
    image: tu-usuario/eureka-apple-pay:latest
    ports:
      - "8000:8000"
    environment:
      - APPLE_KEY_ID=YOUR_APPLE_KEY_ID
      - APPLE_ISSUER_ID=YOUR_APPLE_ISSUER_ID
      - APPLE_BUNDLE_ID=com.yourcompany.yourapp
      - APPLE_ENVIRONMENT=sandbox
    volumes:
      - ./secrets:/app/secrets:ro
```

## 🔄 Actualizar la Imagen

Para actualizar la imagen después de cambios:

```bash
# 1. Reconstruir la imagen
docker build -t tu-usuario/eureka-apple-pay:latest .

# 2. Subir la nueva versión
docker push tu-usuario/eureka-apple-pay:latest

# 3. En el servidor, actualizar la imagen
docker pull tu-usuario/eureka-apple-pay:latest
docker-compose up -d --force-recreate
```

## ⚠️ Notas Importantes

1. **Seguridad**: Nunca subas archivos con secretos (claves privadas, tokens, etc.) a Docker Hub
2. **`.dockerignore`**: Asegúrate de que tu `.dockerignore` excluya archivos sensibles
3. **Tags**: Usa tags específicos para versiones en producción (`v1.0.0`) y `latest` para desarrollo
4. **Tamaño**: Optimiza tu Dockerfile para crear imágenes pequeñas y rápidas de descargar

## 🆘 Solución de Problemas

### Error: "denied: requested access to the resource is denied"
- Verifica que estés autenticado: `docker login`
- Verifica que el nombre de usuario y nombre de imagen sean correctos

### Error: "unauthorized: authentication required"
- Vuelve a iniciar sesión: `docker logout` y luego `docker login`

### La imagen es muy grande
- Revisa tu Dockerfile y usa multi-stage builds
- Elimina archivos innecesarios con `.dockerignore`
- Considera usar distroless o alpine images

