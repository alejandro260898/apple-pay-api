"""
Apple Pay API - Punto de entrada principal
API para gestionar suscripciones de iPhone usando original_transaction_id
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
from app.config import settings
from app.schemas.subscription import HealthCheckResponse

# Crear instancia de FastAPI
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API para gestionar suscripciones de iPhone usando original_transaction_id",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar dominios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir rutas de Apple Store Server API
from app.routes.apple_subscriptions import router as apple_subscriptions_router
app.include_router(apple_subscriptions_router)

# Endpoint raíz
@app.get("/", response_model=HealthCheckResponse)
async def root():
    """
    Endpoint raíz de la API
    """
    return HealthCheckResponse(
        status="ok",
        timestamp=datetime.now(),
        version=settings.app_version
    )

# Endpoint de salud global
@app.get("/health", response_model=HealthCheckResponse)
async def health():
    """
    Endpoint de salud global
    """
    return HealthCheckResponse(
        status="ok",
        timestamp=datetime.now(),
        version=settings.app_version
    )

# Manejo de errores global
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return {"error": "Endpoint no encontrado", "detail": str(exc)}

@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return {"error": "Error interno del servidor", "detail": "Contactar al administrador"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )


