from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

def test_health_check() -> None:
   with TestClient(app) as client:
      response = client.get("/health")

   assert response.status_code == 200
   assert response.json() == {"status": "ok"}

def test_database_health_check(client: TestClient) -> None:
   response = client.get("/health/database")

   assert response.status_code == 200
   assert response.json() == {"status": "ok"}