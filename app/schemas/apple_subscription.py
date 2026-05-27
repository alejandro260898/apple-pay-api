"""
Modelos Pydantic para suscripciones de Apple
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class SubscriptionStatus(str, Enum):
    """Estados posibles de una suscripción de Apple"""
    ACTIVE = "ACTIVE"                    # Suscripción activa
    EXPIRED = "EXPIRED"                  # Expiró y no se renovó
    BILLING_RETRY = "BILLING_RETRY"      # Problema de pago, reintentando
    BILLING_GRACE_PERIOD = "GRACE_PERIOD"  # Período de gracia
    REVOKED = "REVOKED"                  # Reembolsada por Apple


class AutoRenewStatus(int, Enum):
    """Estado de auto-renovación"""
    OFF = 0  # Usuario canceló
    ON = 1   # Se renovará automáticamente


class AppleSubscriptionRequest(BaseModel):
    """Request desde la app Flutter"""
    transaction_id: str = Field(..., description="Purchase ID de Apple (purchaseDetails.purchaseID)")
    product_id: str = Field(..., description="Product ID de la suscripción")
    user_id: str = Field(..., description="ID del usuario en tu sistema")
    receipt_data: Optional[str] = Field(None, description="Receipt data opcional (base64)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "transaction_id": "1000000123456789",
                "product_id": "com.tuapp.subscription.monthly",
                "user_id": "user_123",
                "receipt_data": "base64_encoded_receipt_data"
            }
        }


class SubscriptionStatusResponse(BaseModel):
    """Respuesta del endpoint de verificación"""
    success: bool
    original_transaction_id: Optional[str] = None
    transaction_id: Optional[str] = None
    product_id: Optional[str] = None
    purchase_date: Optional[int] = None  # Timestamp en milisegundos
    expires_date: Optional[int] = None   # Timestamp en milisegundos
    is_active: bool = False
    subscription_status: Optional[str] = None
    auto_renew_enabled: Optional[bool] = None
    environment: str = "sandbox"
    error: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "original_transaction_id": "1000000123456789",
                "transaction_id": "1000000123456790",
                "product_id": "com.tuapp.subscription.monthly",
                "purchase_date": 1698765432000,
                "expires_date": 1701357432000,
                "is_active": True,
                "subscription_status": "ACTIVE",
                "auto_renew_enabled": True,
                "environment": "sandbox"
            }
        }


class SubscriptionStatusRequest(BaseModel):
    """Request para obtener estado de suscripción existente"""
    original_transaction_id: str = Field(..., description="Original Transaction ID de la suscripción")
    
    class Config:
        json_schema_extra = {
            "example": {
                "original_transaction_id": "1000000123456789"
            }
        }


class AppleErrorResponse(BaseModel):
    """Respuesta de error estándar"""
    success: bool = False
    error: str
    error_code: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": False,
                "error": "Transaction not found",
                "error_code": "4040001",
                "timestamp": "2024-01-01T00:00:00Z"
            }
        }
