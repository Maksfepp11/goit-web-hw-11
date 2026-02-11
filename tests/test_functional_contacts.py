import pytest
from fastapi.testclient import TestClient
import sys
import os
os.environ["SQLALCHEMY_DATABASE_URL"] = "sqlite:///./test.db"
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from main import app

# def test_health_check():
#     response = client.get("/")
#     assert response.status_code == 200

client = TestClient(app)

# def test_read_main():
#     response = client.get("/")
#     assert response.status_code == 200


def test_get_contacts_unauthorized():
    response = client.get("/contacts/")
    assert response.status_code == 401

def test_signup_route_exists():
    response = client.post("/signup", json={
        "email": "test_unique_123@example.com", 
        "password": "password123"
    })
    assert response.status_code in [201, 409]