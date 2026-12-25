from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def get_token(email: str, password: str) -> str:
    res = client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert res.status_code == 200
    return res.json()["access_token"]

def test_login_invalid_password():
    res = client.post(
        "/api/v1/auth/login",
        data={"username": "admin@kdc-dummy.in", "password": "WrongPassword!"},
    )
    assert res.status_code == 401

def test_admin_login_and_me():
    token = get_token("admin@kdc-dummy.in", "Admin@1234")
    res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["email"] == "admin@kdc-dummy.in"
    assert data["role"]["name"] == "super_admin"

def test_rbac_blocks_non_admin_user_creation():
    admin_token = get_token("admin@kdc-dummy.in", "Admin@1234")

    supervisor_payload = {
        "employee_code": "KDC-SUP-TEST1",
        "full_name": "Test Site Supervisor",
        "email": "sup.test1@kdc-dummy.in",
        "phone": "+91-9000000099",
        "password": "Supervisor@123",
        "role_name": "site_supervisor",
    }
    create_res = client.post(
        "/api/v1/auth/users",
        json=supervisor_payload,
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert create_res.status_code in (201, 400)

    sup_token = get_token("sup.test1@kdc-dummy.in", "Supervisor@123")
    forbidden_res = client.post(
        "/api/v1/auth/users",
        json={
            "employee_code": "KDC-UNAUTH-01",
            "full_name": "Unauthorized User",
            "email": "unauth@kdc-dummy.in",
            "password": "Password@123",
            "role_name": "management",
        },
        headers={"Authorization": f"Bearer {sup_token}"},
    )
    assert forbidden_res.status_code == 403
