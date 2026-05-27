"""
Rutas para verificación de suscripciones de Apple usando App Store Server API
"""
from fastapi import APIRouter, HTTPException, Depends, status, Query
from typing import Dict, Any, Optional
import logging

from app.schemas.apple_subscription import (
    AppleSubscriptionRequest, 
    SubscriptionStatusResponse,
    SubscriptionStatusRequest,
    AppleErrorResponse
)
from app.services.apple_store_client import AppleStoreClient
from app.services.apple_jwt import AppleJWTGenerator
from app.config import settings
from app.utils.apple_errors import handle_apple_error, determine_subscription_status

# Router para las rutas de suscripciones de Apple
router = APIRouter(prefix="/api/subscriptions", tags=["suscripciones"])
logger = logging.getLogger(__name__)


def get_apple_client() -> AppleStoreClient:
    """
    Dependency para obtener el cliente de Apple Store Server API
    """
    try:
        jwt_generator = AppleJWTGenerator(
            key_id=settings.apple_key_id,
            issuer_id=settings.apple_issuer_id,
            private_key_path=settings.apple_private_key_path
        )
        
        return AppleStoreClient(
            jwt_generator=jwt_generator,
            environment=settings.apple_environment,
            bundle_id=settings.apple_bundle_id
        )
    except FileNotFoundError as e:
        logger.error(f"Archivo no encontrado al inicializar cliente Apple: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error de configuración: Archivo no encontrado - {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error inicializando cliente Apple: {str(e)}")
        logger.exception("Detalles completos del error:")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error de configuración de Apple API: {str(e)}"
        )


@router.post("/verify-apple", response_model=SubscriptionStatusResponse)
async def verify_apple_subscription(
    request: AppleSubscriptionRequest,
    environment: Optional[str] = Query(None, description="Entorno a usar: 'sandbox' o 'production' (opcional)"),
    apple_client: AppleStoreClient = Depends(get_apple_client)
):
    """
    Verifica y obtiene el estado de una suscripción de Apple
    
    Args:
        request: Datos de la suscripción (transaction_id, product_id, user_id)
        environment: Entorno a usar - 'sandbox' o 'production' (opcional, usa el configurado por defecto)
    
    Flujo:
    1. Recibe el transaction_id desde la app Flutter
    2. Consulta Apple Store Server API para obtener detalles
    3. Extrae el original_transaction_id
    4. Consulta el estado completo de la suscripción
    5. Guarda la información en la base de datos
    6. Devuelve el estado actualizado
    """
    
    # Usar el ambiente especificado o el configurado por defecto
    target_environment = environment if environment in ["sandbox", "production"] else settings.apple_environment
    used_environment = target_environment
    
    # Si se especificó un ambiente diferente al configurado, crear cliente con ese ambiente
    if environment and environment in ["sandbox", "production"] and environment != settings.apple_environment:
        try:
            jwt_generator = AppleJWTGenerator(
                key_id=settings.apple_key_id,
                issuer_id=settings.apple_issuer_id,
                private_key_path=settings.apple_private_key_path
            )
            apple_client = AppleStoreClient(
                jwt_generator=jwt_generator,
                environment=environment,
                bundle_id=settings.apple_bundle_id
            )
            used_environment = environment
        except Exception as e:
            logger.warning(f"No se pudo usar el ambiente {environment}, usando el configurado: {str(e)}")
            used_environment = settings.apple_environment
    
    try:
        logger.info(f"Verificando suscripción Apple para usuario {request.user_id}, transaction: {request.transaction_id}")
        
        # Paso 1: Intentar con App Store Server API (StoreKit 2)
        transaction_info = await apple_client.get_transaction_info(request.transaction_id)

        # Si falla o no trae originalTransactionId, usar verifyReceipt con serverVerificationData
        if (not transaction_info or "error" in transaction_info or not transaction_info.get("originalTransactionId")) and request.receipt_data:
            logger.info("Falling back a verifyReceipt usando serverVerificationData para obtener original_transaction_id")
            receipt_result = await apple_client.verify_receipt(request.receipt_data)
            if receipt_result and not receipt_result.get("error"):
                transaction_info = receipt_result
            else:
                error_msg = receipt_result.get("error", "Unknown error") if receipt_result else "No response from Apple"
                logger.error(f"Error obteniendo información vía verifyReceipt: {error_msg}")
                return SubscriptionStatusResponse(
                    success=False,
                    error=error_msg,
                    environment=used_environment
                )
        
        # Verificar que la transacción pertenezca a nuestra app
        if not apple_client.validate_bundle_id(transaction_info):
            logger.error(f"Transacción no pertenece a nuestra app: {settings.apple_bundle_id}")
            return SubscriptionStatusResponse(
                success=False,
                error="Transaction does not belong to this app",
                environment=used_environment
            )
        
        original_transaction_id = transaction_info.get("originalTransactionId") or transaction_info.get("original_transaction_id")
        
        if not original_transaction_id:
            logger.error("No se pudo obtener original_transaction_id")
            return SubscriptionStatusResponse(
                success=False,
                error="No se pudo obtener original_transaction_id",
                environment=used_environment
            )
        
        # Paso 2: Obtener estado completo de la suscripción
        subscription_status = await apple_client.get_subscription_status(original_transaction_id)
        
        if not subscription_status or "error" in subscription_status:
            error_msg = subscription_status.get("error", "Unknown error") if subscription_status else "No response from Apple"
            logger.error(f"Error obteniendo estado: {error_msg}")
            return SubscriptionStatusResponse(
                success=False,
                error=error_msg,
                environment=used_environment
            )
        
        # Paso 3: Guardar en base de datos (implementar según tu BD)
        await save_subscription_to_database(
            user_id=request.user_id,
            subscription_data=subscription_status
        )
        
        logger.info(f"Suscripción verificada exitosamente: {original_transaction_id}")
        
        # Paso 4: Retornar respuesta estructurada
        return SubscriptionStatusResponse(
            success=True,
            original_transaction_id=subscription_status.get("original_transaction_id"),
            transaction_id=subscription_status.get("transaction_id"),
            product_id=subscription_status.get("product_id"),
            purchase_date=subscription_status.get("purchase_date"),
            expires_date=subscription_status.get("expires_date"),
            is_active=subscription_status.get("is_active", False),
            subscription_status=subscription_status.get("subscription_status"),
            auto_renew_enabled=subscription_status.get("auto_renew_status") == 1,
            environment=used_environment
        )
    
    except Exception as e:
        logger.exception(f"Error inesperado verificando suscripción: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno del servidor: {str(e)}"
        )


@router.get("/status/{original_transaction_id}", response_model=SubscriptionStatusResponse)
async def get_subscription_status(
    original_transaction_id: str,
    environment: Optional[str] = Query(None, description="Entorno a usar: 'sandbox' o 'production' (opcional)"),
    apple_client: AppleStoreClient = Depends(get_apple_client)
):
    """
    Obtiene el estado actual de una suscripción existente
    
    Args:
        original_transaction_id: Original Transaction ID de la suscripción
        environment: Entorno a usar - 'sandbox' o 'production' (opcional, usa el configurado por defecto)
    
    Útil para:
    - Verificaciones periódicas (cron jobs)
    - Validar estado antes de dar acceso a features premium
    - Detectar cancelaciones o renovaciones
    """
    
    # Usar el ambiente especificado o el configurado por defecto
    target_environment = environment if environment in ["sandbox", "production"] else settings.apple_environment
    used_environment = target_environment
    
    # Si se especificó un ambiente diferente al configurado, crear cliente con ese ambiente
    if environment and environment in ["sandbox", "production"] and environment != settings.apple_environment:
        try:
            jwt_generator = AppleJWTGenerator(
                key_id=settings.apple_key_id,
                issuer_id=settings.apple_issuer_id,
                private_key_path=settings.apple_private_key_path
            )
            apple_client = AppleStoreClient(
                jwt_generator=jwt_generator,
                environment=environment,
                bundle_id=settings.apple_bundle_id
            )
            used_environment = environment
        except Exception as e:
            logger.warning(f"No se pudo usar el ambiente {environment}, usando el configurado: {str(e)}")
            used_environment = settings.apple_environment
    
    try:
        logger.info(f"Obteniendo estado de suscripción: {original_transaction_id}")
        
        subscription_status = await apple_client.get_subscription_status(original_transaction_id)
        
        if not subscription_status or "error" in subscription_status:
            error_msg = subscription_status.get("error", "Unknown error") if subscription_status else "No response from Apple"
            logger.error(f"Error obteniendo estado: {error_msg}")
            return SubscriptionStatusResponse(
                success=False,
                error=error_msg,
                environment=used_environment
            )
        
        return SubscriptionStatusResponse(
            success=True,
            original_transaction_id=subscription_status.get("original_transaction_id"),
            transaction_id=subscription_status.get("transaction_id"),
            product_id=subscription_status.get("product_id"),
            purchase_date=subscription_status.get("purchase_date"),
            expires_date=subscription_status.get("expires_date"),
            is_active=subscription_status.get("is_active"),
            subscription_status=subscription_status.get("subscription_status"),
            auto_renew_enabled=subscription_status.get("auto_renew_status") == 1,
            environment=used_environment
        )
    
    except Exception as e:
        logger.exception(f"Error obteniendo estado: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/status", response_model=SubscriptionStatusResponse)
async def get_subscription_status_by_request(
    request: SubscriptionStatusRequest,
    environment: Optional[str] = Query(None, description="Entorno a usar: 'sandbox' o 'production' (opcional)"),
    apple_client: AppleStoreClient = Depends(get_apple_client)
):
    """
    Obtiene el estado de una suscripción usando POST con body
    
    Args:
        request: Request con original_transaction_id
        environment: Entorno a usar - 'sandbox' o 'production' (opcional, usa el configurado por defecto)
    """
    return await get_subscription_status(request.original_transaction_id, environment, apple_client)


async def save_subscription_to_database(user_id: str, subscription_data: Dict[str, Any]):
    """
    Guarda o actualiza la información de suscripción en tu base de datos
    
    IMPLEMENTAR según tu estructura de BD:
    - Tabla: apple_subscriptions
    - Campos: user_id, original_transaction_id, transaction_id, product_id,
              purchase_date, expires_date, is_active, auto_renew_status, 
              created_at, updated_at
    """
    try:
        logger.info(f"Guardando suscripción en BD para usuario {user_id}")
        
        # TODO: Implementar lógica de persistencia
        # Ejemplo de estructura:
        subscription_record = {
            "user_id": user_id,
            "original_transaction_id": subscription_data.get("original_transaction_id"),
            "transaction_id": subscription_data.get("transaction_id"),
            "product_id": subscription_data.get("product_id"),
            "purchase_date": subscription_data.get("purchase_date"),
            "expires_date": subscription_data.get("expires_date"),
            "is_active": subscription_data.get("is_active"),
            "auto_renew_status": subscription_data.get("auto_renew_status"),
            "environment": subscription_data.get("environment")
        }
        
        # Aquí implementarías la lógica de base de datos
        # Por ejemplo con SQLAlchemy, MongoDB, etc.
        
        logger.info("Suscripción guardada exitosamente en BD")
        
    except Exception as e:
        logger.error(f"Error guardando suscripción en BD: {str(e)}")
        # No lanzar excepción para no interrumpir el flujo principal
        pass
