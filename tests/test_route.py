import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_get_contacts_route():
    response = client.get("/api/contacts/")
    assert response.status_code in [200, 401]

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200