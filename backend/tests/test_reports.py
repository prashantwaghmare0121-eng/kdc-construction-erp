from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_expenditure_summary_and_csv_export():
    login_res = client.post(
        "/api/v1/auth/login",
        data={"username": "admin@kdc-dummy.in", "password": "Admin@1234"},
    )
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    sum_res = client.get("/api/v1/reports/expenditure/summary", headers=headers)
    assert sum_res.status_code == 200
    assert isinstance(sum_res.json(), list)

    csv_res = client.get("/api/v1/reports/expenditure/export.csv", headers=headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
