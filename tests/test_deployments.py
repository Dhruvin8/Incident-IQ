
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def create_test_deployment():
    return client.post(
        "/api/v1/deployments/",
        json={
            "service_name": "payment-service",
            "version": "v2.4.0",
            "environment": "production",
            "status": "SUCCESS",
        },
    )


def test_create_deployment():
    response = create_test_deployment()

    assert response.status_code == 201

    data = response.json()

    assert data["service_name"] == "payment-service"
    assert data["version"] == "v2.4.0"
    assert data["environment"] == "production"
    assert data["status"] == "SUCCESS"
    assert "id" in data
    assert "deployed_at" in data


def test_get_all_deployments():
    created = create_test_deployment()
    deployment_id = created.json()["id"]

    response = client.get("/api/v1/deployments/")

    assert response.status_code == 200

    deployment_ids = [
        deployment["id"] for deployment in response.json()
    ]

    assert deployment_id in deployment_ids


def test_get_deployments_by_service():
    created = create_test_deployment()
    deployment_id = created.json()["id"]

    response = client.get(
        "/api/v1/deployments/service/payment-service"
    )

    assert response.status_code == 200

    deployment_ids = [
        deployment["id"] for deployment in response.json()
    ]

    assert deployment_id in deployment_ids


def test_invalid_deployment_status():
    response = client.post(
        "/api/v1/deployments/",
        json={
            "service_name": "payment-service",
            "version": "v2.4.0",
            "environment": "production",
            "status": "UNKNOWN",
        },
    )

    assert response.status_code == 422


def test_missing_deployment_fields():
    response = client.post(
        "/api/v1/deployments/",
        json={
            "service_name": "payment-service",
        },
    )

    assert response.status_code == 422
