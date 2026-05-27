"""
Cliente para Apple Store Server API
"""
import httpx
import jwt
import time
import logging
from typing import Dict, Optional, Any
from app.services.apple_jwt import AppleJWTGenerator
from app.config import settings

logger = logging.getLogger(__name__)


class AppleStoreClient:
    """Cliente para interactuar con Apple Store Server API"""
    
    def __init__(self, jwt_generator: AppleJWTGenerator, environment: str, bundle_id: str):
        self.jwt_generator = jwt_generator
        self.base_url = settings.apple_api_urls[environment]
        self.bundle_id = bundle_id
        self.environment = environment
    
    def _get_headers(self) -> Dict[str, str]:
        """Genera headers con JWT token fresco"""
        try:
            token = self.jwt_generator.generate_token(self.bundle_id)
            logger.debug(f"JWT generado para bundle_id: {self.bundle_id}, environment: {self.environment}")
            return {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json"
            }
        except Exception as e:
            logger.error(f"Error generando JWT para headers: {str(e)}")
            raise
    
    async def get_transaction_info(self, transaction_id: str) -> Optional[Dict[str, Any]]:
        """
        Obtiene información de una transacción específica
        
        Args:
            transaction_id: Transaction ID de Apple (purchaseID desde Flutter)
        
        Returns:
            Información decodificada de la transacción o None si hay error
        """
        url = f"{self.base_url}/inApps/v1/transactions/{transaction_id}"
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.get(url, headers=self._get_headers())
                
                if response.status_code == 200:
                    data = response.json()
                    logger.debug(f"Respuesta de Apple para transaction_id {transaction_id}: {data}")
                    # Apple devuelve los datos en formato JWS (signed token)
                    signed_transaction = data.get("signedTransaction") or data.get("signedTransactionInfo")
                    if signed_transaction:
                        return self._decode_signed_transaction(signed_transaction)
                    else:
                        logger.warning(
                            "No se encontró signedTransaction/signedTransactionInfo en la respuesta. Esto puede indicar que el transaction_id no existe o no pertenece a tu app"
                        )
                        return {"error": "No signed transaction found", "details": "Transaction ID not found or doesn't belong to your app"}
                
                elif response.status_code == 404:
                    logger.warning(f"Transacción no encontrada: {transaction_id}")
                    return {"error": "Transaction not found"}
                elif response.status_code == 401:
                    logger.error(f"Token JWT inválido o expirado en get_transaction_info. Status: {response.status_code}")
                    logger.error(f"Response body: {response.text}")
                    # Intentar decodificar el JWT generado para debugging
                    try:
                        current_token = self.jwt_generator.generate_token(self.bundle_id)
                        decoded = jwt.decode(current_token, options={"verify_signature": False})
                        logger.error(f"JWT generado contiene: {decoded}")
                        logger.error(f"Verifica: key_id={settings.apple_key_id}, issuer_id={settings.apple_issuer_id}, bundle_id={self.bundle_id}")
                    except Exception as e:
                        logger.error(f"No se pudo decodificar JWT para debugging: {str(e)}")
                    return {"error": "Invalid or expired JWT token"}
                else:
                    logger.error(f"Error de Apple API: {response.status_code}")
                    return {"error": f"Apple API error: {response.status_code}"}
            
            except httpx.TimeoutException:
                logger.error("Timeout al consultar Apple API")
                return {"error": "Request timeout"}
            except Exception as e:
                logger.error(f"Error en request: {str(e)}")
                return {"error": f"Request failed: {str(e)}"}
    
    async def get_subscription_status(self, original_transaction_id: str) -> Optional[Dict[str, Any]]:
        """
        Obtiene el estado actual de una suscripción
        
        Args:
            original_transaction_id: Original Transaction ID de la suscripción
        
        Returns:
            Estado completo de la suscripción con todas las renovaciones
        """
        url = f"{self.base_url}/inApps/v1/subscriptions/{original_transaction_id}"
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.get(url, headers=self._get_headers())
                
                if response.status_code == 200:
                    data = response.json()
                    parsed = self._parse_subscription_status(data)
                    if parsed.get("error") == "No transaction data found":
                        logger.info("No lastTransactions en subscriptions. Haciendo fallback a history API...")
                        history = await self.get_transaction_history(original_transaction_id)
                        if history and not history.get("error"):
                            return history
                    return parsed
                elif response.status_code == 404:
                    logger.warning(f"Suscripción no encontrada: {original_transaction_id}")
                    return {"error": "Subscription not found"}
                elif response.status_code == 401:
                    logger.error(f"Token JWT inválido o expirado en get_subscription_status. Status: {response.status_code}")
                    logger.error(f"Response body: {response.text}")
                    # Intentar decodificar el JWT generado para debugging
                    try:
                        current_token = self.jwt_generator.generate_token(self.bundle_id)
                        decoded = jwt.decode(current_token, options={"verify_signature": False})
                        logger.error(f"JWT generado contiene: {decoded}")
                        logger.error(f"Verifica: key_id={settings.apple_key_id}, issuer_id={settings.apple_issuer_id}, bundle_id={self.bundle_id}")
                    except Exception as e:
                        logger.error(f"No se pudo decodificar JWT para debugging: {str(e)}")
                    return {"error": "Invalid or expired JWT token"}
                else:
                    logger.error(f"Error de Apple API: {response.status_code}")
                    return {"error": f"Apple API error: {response.status_code}"}
            
            except httpx.TimeoutException:
                logger.error("Timeout al consultar Apple API")
                return {"error": "Request timeout"}
            except Exception as e:
                logger.error(f"Error en request: {str(e)}")
                return {"error": f"Request failed: {str(e)}"}

    async def get_transaction_history(self, original_transaction_id: str) -> Dict[str, Any]:
        """Obtiene historial de transacciones y retorna la más reciente decodificada."""
        url = f"{self.base_url}/inApps/v1/history/{original_transaction_id}?revoked=false"
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.get(url, headers=self._get_headers())
                if response.status_code == 200:
                    data = response.json()
                    # 'signedTransactions' puede venir en 'signedTransactions' o en 'items[*].signedTransaction'
                    signed_transactions = data.get("signedTransactions")
                    if not signed_transactions and isinstance(data.get("items"), list) and data["items"]:
                        # tomar el último item
                        last_item = data["items"][0]
                        signed_transactions = [last_item.get("signedTransaction")]

                    if signed_transactions:
                        latest_signed = signed_transactions[-1]
                        tx = self._decode_signed_transaction(latest_signed)
                        if tx and not tx.get("error"):
                            return {
                                "original_transaction_id": tx.get("originalTransactionId"),
                                "transaction_id": tx.get("transactionId"),
                                "product_id": tx.get("productId"),
                                "purchase_date": tx.get("purchaseDate"),
                                "expires_date": tx.get("expiresDate"),
                                "is_active": self._is_subscription_active(tx),
                                "subscription_status": None,
                                "auto_renew_status": None,
                                "environment": self.environment,
                                "raw_transaction": tx,
                            }
                    logger.warning("No transaction data found in history response")
                    return {"error": "No transaction data found"}
                elif response.status_code == 404:
                    return {"error": "Subscription history not found"}
                elif response.status_code == 401:
                    return {"error": "Invalid or expired JWT token"}
                else:
                    return {"error": f"Apple API error: {response.status_code}"}
            except httpx.TimeoutException:
                return {"error": "Request timeout"}
            except Exception as e:
                return {"error": f"Request failed: {str(e)}"}
    
    async def verify_receipt(self, receipt_data_base64: str) -> Dict[str, Any]:
        """
        Valida el recibo (legacy verifyReceipt) usando el serverVerificationData
        devuelto por Flutter (StoreKit 1) para extraer el original_transaction_id.

        Nota: Apple requiere `password` (shared secret) para suscripciones auto‑renovables.
        """
        url = settings.apple_sandbox_url if self.environment == "sandbox" else settings.apple_store_url
        payload: Dict[str, Any] = {
            "receipt-data": receipt_data_base64,
            # "exclude-old-transactions": True  # opcional
        }
        if settings.apple_shared_secret:
            payload["password"] = settings.apple_shared_secret

        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(url, json=payload)
                data = response.json()

                # Si se envió al ambiente equivocado, Apple responde con status 21007/21008
                status = data.get("status")
                if status == 21007 and self.environment != "sandbox":
                    # reenviar a sandbox automáticamente
                    sandbox_resp = await client.post(settings.apple_sandbox_url, json=payload)
                    data = sandbox_resp.json()
                elif status == 21008 and self.environment != "production":
                    prod_resp = await client.post(settings.apple_store_url, json=payload)
                    data = prod_resp.json()

                if data.get("status") == 0:
                    # Buscar el último item de suscripción para obtener original_transaction_id
                    latest = None
                    if isinstance(data.get("latest_receipt_info"), list) and data["latest_receipt_info"]:
                        latest = data["latest_receipt_info"][-1]
                    elif isinstance(data.get("receipt", {}).get("in_app"), list) and data["receipt"]["in_app"]:
                        latest = data["receipt"]["in_app"][-1]

                    if latest:
                        return {
                            "originalTransactionId": latest.get("original_transaction_id"),
                            "transactionId": latest.get("transaction_id"),
                            "productId": latest.get("product_id"),
                            "bundleId": data.get("receipt", {}).get("bundle_id"),
                            "raw": data,
                        }
                    return {"error": "No in_app items in receipt"}

                # Mapear errores conocidos
                return {"error": f"verifyReceipt failed", "status": data.get("status"), "raw": data}
            except httpx.TimeoutException:
                logger.error("Timeout en verifyReceipt")
                return {"error": "Request timeout"}
            except Exception as e:
                logger.error(f"Error en verifyReceipt: {str(e)}")
                return {"error": f"Request failed: {str(e)}"}

    def _decode_signed_transaction(self, signed_token: str) -> Dict[str, Any]:
        """
        Decodifica el JWS (JSON Web Signature) que Apple envía
        
        IMPORTANTE: Apple firma sus respuestas. Para producción, debes validar
        la firma usando las claves públicas de Apple.
        """
        try:
            # Decodificar sin verificar (para desarrollo/sandbox)
            # En producción, verificar con las claves públicas de Apple
            decoded = jwt.decode(signed_token, options={"verify_signature": False})
            return decoded
        except Exception as e:
            logger.error(f"Error decodificando signed transaction: {str(e)}")
            return {"error": f"Decode error: {str(e)}"}
    
    def _parse_subscription_status(self, raw_data: Dict) -> Dict[str, Any]:
        """Parsea y estructura la respuesta de estado de suscripción"""
        try:
            data_list = raw_data.get("data", [])
            data = data_list[0] if data_list else {}
            last_transactions_list = data.get("lastTransactions", [])
            last_transactions = last_transactions_list[0] if last_transactions_list else {}
            
            # Decodificar el signed transaction más reciente
            if last_transactions:
                signed_transaction = last_transactions.get("signedTransaction") or last_transactions.get("signedTransactionInfo")
                if signed_transaction:
                    transaction_info = self._decode_signed_transaction(signed_transaction)
                    
                    return {
                        "original_transaction_id": transaction_info.get("originalTransactionId"),
                        "transaction_id": transaction_info.get("transactionId"),
                        "product_id": transaction_info.get("productId"),
                        "purchase_date": transaction_info.get("purchaseDate"),
                        "expires_date": transaction_info.get("expiresDate"),
                        "is_active": self._is_subscription_active(transaction_info),
                        "subscription_status": data.get("status"),
                        "auto_renew_status": data.get("autoRenewStatus"),
                        "environment": self.environment,
                        "raw_transaction": transaction_info
                    }
            
            # Si no hay transacciones en esta respuesta, devolvemos un error controlado
            logger.warning(f"subscriptions response sin lastTransactions. raw={raw_data}")
            return {"error": "No transaction data found"}
            
        except Exception as e:
            logger.error(f"Error parseando subscription status: {str(e)}")
            return {"error": f"Parse error: {str(e)}"}
    
    def _is_subscription_active(self, transaction_info: Dict) -> bool:
        """Determina si la suscripción está activa"""
        try:
            expires_date_ms = transaction_info.get("expiresDate")
            
            if not expires_date_ms:
                return False
            
            current_time_ms = int(time.time() * 1000)
            return int(expires_date_ms) > current_time_ms
            
        except Exception as e:
            logger.error(f"Error verificando estado activo: {str(e)}")
            return False
    
    def validate_bundle_id(self, transaction_info: Dict) -> bool:
        """
        Verifica que la transacción pertenezca a tu app
        
        Args:
            transaction_info: Información de la transacción
            
        Returns:
            True si la transacción pertenece a tu app
        """
        try:
            bundle_id = transaction_info.get("bundleId")
            return bundle_id == self.bundle_id
        except Exception as e:
            logger.error(f"Error validando bundle ID: {str(e)}")
            return False
