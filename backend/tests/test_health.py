"""Developer Header
HE: בדיקה בסיסית שהשרת עולה ושנקודת הבריאות מחזירה "ok".
HE: בודקת את GET /api/health.
EN: Basic test that the server starts and the health endpoint returns "ok".
EN: Tests GET /api/health.
"""

from fastapi.testclient import TestClient

from app.main import app


def test_health_returns_ok() -> None:
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
