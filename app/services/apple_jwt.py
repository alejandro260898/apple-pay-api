"""
Generador de JWT para Apple App Store Server API
"""
import jwt
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class AppleJWTGenerator:
    """Generador de tokens JWT para Apple App Store Server API"""
    
    def __init__(self, key_id: str, issuer_id: str, private_key_path: str):
        self.key_id = key_id
        self.issuer_id = issuer_id
        self.private_key = self._load_private_key(private_key_path)
    
    def _load_private_key(self, key_path: str) -> str:
        """Carga la clave privada desde el archivo .p8"""
        try:
            import os
            # Verificar que el archivo existe
            if not os.path.exists(key_path):
                logger.error(f"Archivo de clave privada no encontrado en: {key_path}")
                logger.error(f"Directorio actual: {os.getcwd()}")
                logger.error(f"Ruta absoluta intentada: {os.path.abspath(key_path)}")
                raise FileNotFoundError(f"Archivo de clave privada no encontrado: {key_path}")
            
            with open(key_path, 'r') as key_file:
                key_content = key_file.read()
                if not key_content.strip():
                    logger.error(f"El archivo de clave privada está vacío: {key_path}")
                    raise ValueError(f"El archivo de clave privada está vacío: {key_path}")
                return key_content
        except FileNotFoundError:
            raise
        except Exception as e:
            logger.error(f"Error cargando clave privada: {str(e)}")
            raise
    
    def generate_token(self, bundle_id: str, expiration_minutes: int = 20) -> str:
        """
        Genera un JWT token firmado para Apple App Store Server API
        
        Args:
            bundle_id: Bundle ID de tu aplicación iOS
            expiration_minutes: Tiempo de expiración del token (máx 60 min)
        
        Returns:
            Token JWT firmado
        """
        try:
            now = int(time.time())
            
            # Validar que la clave privada existe y tiene formato correcto
            if not self.private_key or not self.private_key.strip():
                raise ValueError("Clave privada vacía o inválida")
            
            if "BEGIN PRIVATE KEY" not in self.private_key:
                logger.warning("La clave privada podría no tener el formato correcto")
            
            headers = {
                "alg": "ES256",
                "kid": self.key_id,
                "typ": "JWT"
            }
            
            payload = {
                "iss": self.issuer_id,
                "iat": now,
                "exp": now + (expiration_minutes * 60),
                "aud": "appstoreconnect-v1",
                "bid": bundle_id
            }
            
            logger.debug(f"Generando JWT con: key_id={self.key_id}, issuer_id={self.issuer_id}, bundle_id={bundle_id}")
            
            token = jwt.encode(
                payload=payload,
                key=self.private_key,
                algorithm="ES256",
                headers=headers
            )
            
            # Verificar que el token se generó correctamente
            if not token:
                raise ValueError("No se pudo generar el token JWT")
            
            logger.info(f"JWT token generado exitosamente para bundle_id: {bundle_id}")
            logger.debug(f"Token generado (primeros 50 chars): {token[:50]}...")
            
            return token
            
        except jwt.InvalidKeyError as e:
            logger.error(f"Clave privada inválida para JWT: {str(e)}")
            raise Exception(f"Error con la clave privada: {str(e)}. Verifica que el archivo .p8 sea correcto.")
        except Exception as e:
            logger.error(f"Error generando JWT token: {str(e)}")
            logger.exception("Detalles completos del error:")
            raise Exception(f"Error generando JWT token: {str(e)}")
    
    def validate_token(self, token: str) -> bool:
        """
        Valida que un token JWT sea válido (sin verificar firma)
        
        Args:
            token: Token JWT a validar
            
        Returns:
            True si el token es válido, False en caso contrario
        """
        try:
            decoded = jwt.decode(token, options={"verify_signature": False})
            
            # Verificar que no haya expirado
            current_time = int(time.time())
            if decoded.get("exp", 0) < current_time:
                logger.warning("Token JWT expirado")
                return False
            
            # Verificar campos requeridos
            required_fields = ["iss", "iat", "exp", "aud", "bid"]
            for field in required_fields:
                if field not in decoded:
                    logger.warning(f"Token JWT falta campo requerido: {field}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validando token JWT: {str(e)}")
            return False
