"""
Configuración de la aplicación Apple Pay API
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuraciones de la aplicación"""
    
    # Configuración de la API
    app_name: str = "Apple Pay API"
    app_version: str = "1.0.2"
    debug: bool = False
    
    # Configuración del servidor
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Configuración de Apple App Store Server API
    apple_key_id: str = "YOUR_APPLE_KEY_ID"
    apple_issuer_id: str = "YOUR_APPLE_ISSUER_ID"
    apple_bundle_id: str = "com.yourcompany.yourapp"
    apple_environment: str = "sandbox"  # o 'production' para producción
    apple_private_key_path: str = "/app/secrets/AuthKey_YOUR_APPLE_KEY_ID.p8"
    # Shared secret para verifyReceipt (suscripciones auto���renovables, legacy)
    apple_shared_secret: str = "YOUR_APPLE_SHARED_SECRET"
    
    # URLs de Apple Store Server API
    apple_api_urls: dict = {
        "sandbox": "https://api.storekit-sandbox.itunes.apple.com",
        "production": "https://api.storekit.itunes.apple.com"
    }
    
    # Configuración de Apple Store Server API (legacy - mantener para compatibilidad)
    apple_store_url: str = "https://buy.itunes.apple.com/verifyReceipt"
    apple_sandbox_url: str = "https://sandbox.itunes.apple.com/verifyReceipt"
    
    # Configuración de base de datos (para futuras implementaciones)
    database_url: Optional[str] = None
    
    # Configuración de logging
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Instancia global de configuración
settings = Settings()


