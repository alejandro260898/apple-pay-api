"""
Utilidades para manejo de errores de Apple Store Server API
"""
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


# Códigos de error de Apple Store Server API
APPLE_ERROR_CODES = {
    4040001: "Transaction not found",
    4040002: "Original transaction ID not found", 
    4040003: "App Account Token not found",
    4040004: "Subscription not found",
    4040005: "Notification history not found",
    4040006: "Notification type not supported",
    4000000: "General Bad Request",
    4010000: "Unauthorized - Invalid JWT",
    4290000: "Rate limit exceeded",
    5000000: "Internal server error"
}


def handle_apple_error(status_code: int, error_code: Optional[int] = None) -> str:
    """
    Maneja errores de Apple Store Server API
    
    Args:
        status_code: Código de estado HTTP
        error_code: Código de error específico de Apple
        
    Returns:
        Mensaje de error descriptivo
    """
    if error_code and error_code in APPLE_ERROR_CODES:
        return APPLE_ERROR_CODES[error_code]
    
    if status_code == 401:
        return "JWT token inválido o expirado"
    elif status_code == 404:
        return "Transacción o suscripción no encontrada"
    elif status_code == 429:
        return "Límite de peticiones excedido"
    elif status_code >= 500:
        return "Error en servidores de Apple"
    else:
        return f"Error desconocido: {status_code}"


def determine_subscription_status(transaction_info: Dict) -> str:
    """
    Determina el estado real de la suscripción basado en datos de Apple
    
    Args:
        transaction_info: Información de la transacción de Apple
        
    Returns:
        Estado de la suscripción
    """
    import time
    
    try:
        expires_date = transaction_info.get("expiresDate")
        revocation_date = transaction_info.get("revocationDate")
        
        current_time_ms = int(time.time() * 1000)
        
        if revocation_date:
            return "REVOKED"
        
        if not expires_date:
            return "EXPIRED"
        
        if int(expires_date) > current_time_ms:
            return "ACTIVE"
        else:
            return "EXPIRED"
            
    except Exception as e:
        logger.error(f"Error determinando estado de suscripción: {str(e)}")
        return "UNKNOWN"


def format_timestamp(timestamp_ms: Optional[int]) -> Optional[str]:
    """
    Convierte timestamp en milisegundos a string ISO format
    
    Args:
        timestamp_ms: Timestamp en milisegundos
        
    Returns:
        String en formato ISO o None
    """
    if not timestamp_ms:
        return None
    
    try:
        from datetime import datetime
        timestamp_seconds = timestamp_ms / 1000
        return datetime.fromtimestamp(timestamp_seconds).isoformat() + "Z"
    except Exception as e:
        logger.error(f"Error formateando timestamp: {str(e)}")
        return None
