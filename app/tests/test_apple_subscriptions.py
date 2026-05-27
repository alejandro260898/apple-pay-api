"""
Tests para los endpoints de Apple Store Server API
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock
import json

from app.main import app
from app.schemas.apple_subscription import AppleSubscriptionRequest, SubscriptionStatusRequest

# Cliente de prueba
client = TestClient(app)


class TestAppleSubscriptions:
    """Tests para endpoints de suscripciones de Apple"""
    
    def test_health_endpoint(self):
        """Test del endpoint de salud"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "timestamp" in data
        assert "version" in data

    @patch('app.routes.apple_subscriptions.get_apple_client')
    def test_verify_apple_subscription_success(self, mock_get_client):
        """Test de verificación exitosa de suscripción"""
        # Mock del cliente Apple
        mock_client = Mock()
        mock_client.get_transaction_info = AsyncMock(return_value={
            "originalTransactionId": "1000000123456789",
            "transactionId": "1000000123456790",
            "productId": "com.tuapp.subscription.monthly",
            "purchaseDate": 1698765432000,
            "expiresDate": 1701357432000,
            "bundleId": "com.tuapp.bundleid"
        })
        mock_client.validate_bundle_id = Mock(return_value=True)
        mock_client.get_subscription_status = AsyncMock(return_value={
            "original_transaction_id": "1000000123456789",
            "transaction_id": "1000000123456790",
            "product_id": "com.tuapp.subscription.monthly",
            "purchase_date": 1698765432000,
            "expires_date": 1701357432000,
            "is_active": True,
            "subscription_status": "ACTIVE",
            "auto_renew_status": 1
        })
        mock_get_client.return_value = mock_client

        # Datos de prueba
        request_data = {
            "transaction_id": "1000000123456790",
            "product_id": "com.tuapp.subscription.monthly",
            "user_id": "test_user_123"
        }

        response = client.post("/api/subscriptions/verify-apple", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["original_transaction_id"] == "1000000123456789"
        assert data["is_active"] is True
        assert data["environment"] == "sandbox"

    @patch('app.routes.apple_subscriptions.get_apple_client')
    def test_verify_apple_subscription_transaction_not_found(self, mock_get_client):
        """Test cuando la transacción no se encuentra"""
        # Mock del cliente Apple
        mock_client = Mock()
        mock_client.get_transaction_info = AsyncMock(return_value={
            "error": "Transaction not found"
        })
        mock_get_client.return_value = mock_client

        request_data = {
            "transaction_id": "invalid_transaction",
            "product_id": "com.tuapp.subscription.monthly",
            "user_id": "test_user_123"
        }

        response = client.post("/api/subscriptions/verify-apple", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "error" in data

    @patch('app.routes.apple_subscriptions.get_apple_client')
    def test_verify_apple_subscription_wrong_bundle_id(self, mock_get_client):
        """Test cuando la transacción no pertenece a nuestra app"""
        # Mock del cliente Apple
        mock_client = Mock()
        mock_client.get_transaction_info = AsyncMock(return_value={
            "originalTransactionId": "1000000123456789",
            "transactionId": "1000000123456790",
            "productId": "com.tuapp.subscription.monthly",
            "bundleId": "com.other.app"
        })
        mock_client.validate_bundle_id = Mock(return_value=False)
        mock_get_client.return_value = mock_client

        request_data = {
            "transaction_id": "1000000123456790",
            "product_id": "com.tuapp.subscription.monthly",
            "user_id": "test_user_123"
        }

        response = client.post("/api/subscriptions/verify-apple", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "does not belong to this app" in data["error"]

    @patch('app.routes.apple_subscriptions.get_apple_client')
    def test_get_subscription_status_success(self, mock_get_client):
        """Test de obtención exitosa de estado de suscripción"""
        # Mock del cliente Apple
        mock_client = Mock()
        mock_client.get_subscription_status = AsyncMock(return_value={
            "original_transaction_id": "1000000123456789",
            "transaction_id": "1000000123456790",
            "product_id": "com.tuapp.subscription.monthly",
            "purchase_date": 1698765432000,
            "expires_date": 1701357432000,
            "is_active": True,
            "subscription_status": "ACTIVE",
            "auto_renew_status": 1
        })
        mock_get_client.return_value = mock_client

        response = client.get("/api/subscriptions/status/1000000123456789")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["original_transaction_id"] == "1000000123456789"
        assert data["is_active"] is True

    @patch('app.routes.apple_subscriptions.get_apple_client')
    def test_get_subscription_status_not_found(self, mock_get_client):
        """Test cuando la suscripción no se encuentra"""
        # Mock del cliente Apple
        mock_client = Mock()
        mock_client.get_subscription_status = AsyncMock(return_value={
            "error": "Subscription not found"
        })
        mock_get_client.return_value = mock_client

        response = client.get("/api/subscriptions/status/invalid_id")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "error" in data

    def test_verify_apple_subscription_invalid_request(self):
        """Test con datos de request inválidos"""
        # Request sin campos requeridos
        request_data = {
            "transaction_id": "1000000123456790"
            # Falta product_id y user_id
        }

        response = client.post("/api/subscriptions/verify-apple", json=request_data)
        
        assert response.status_code == 422  # Validation error

    def test_get_subscription_status_by_post(self):
        """Test del endpoint POST para obtener estado"""
        request_data = {
            "original_transaction_id": "1000000123456789"
        }

        with patch('app.routes.apple_subscriptions.get_apple_client') as mock_get_client:
            mock_client = Mock()
            mock_client.get_subscription_status = AsyncMock(return_value={
                "original_transaction_id": "1000000123456789",
                "is_active": True
            })
            mock_get_client.return_value = mock_client

            response = client.post("/api/subscriptions/status", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True

    def test_docs_endpoint(self):
        """Test que la documentación esté disponible"""
        response = client.get("/docs")
        assert response.status_code == 200

    def test_redoc_endpoint(self):
        """Test que ReDoc esté disponible"""
        response = client.get("/redoc")
        assert response.status_code == 200
