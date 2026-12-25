from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def get_token(email: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]

def test_site_level_access_isolation():
    admin_token = get_token("admin@kdc-dummy.in", "Admin@1234")
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 1. Create a dummy project in Kalyan, Maharashtra
    prj_res = client.post(
        "/api/v1/projects",
        json={
            "project_code": "KDC-PRJ-TEST1",
            "name": "KDC Dummy Residency",
            "project_type": "residential",
            "state": "Maharashtra",
            "city": "Kalyan",
            "address": "Nilaje Road, Kalyan",
            "estimated_budget": "50000000.00",
            "status": "in_progress",
        },
        headers=admin_headers,
    )
    if prj_res.status_code == 201:
        project_id = prj_res.json()["id"]
    else:
        projects = client.get("/api/v1/projects", headers=admin_headers).json()
        project_id = next(p["id"] for p in projects if p["project_code"] == "KDC-PRJ-TEST1")

    # 2. Create two sites: Site A and Site B
    site_a_res = client.post(
        "/api/v1/sites",
        json={
            "project_id": project_id,
            "site_code": "KDC-SITE-A",
            "name": "Site A - Wing 1",
            "location_address": "Wing 1, Kalyan",
        },
        headers=admin_headers,
    )
    site_b_res = client.post(
        "/api/v1/sites",
        json={
            "project_id": project_id,
            "site_code": "KDC-SITE-B",
            "name": "Site B - Wing 2",
            "location_address": "Wing 2, Kalyan",
        },
        headers=admin_headers,
    )

    sites = client.get("/api/v1/sites", headers=admin_headers).json()
    site_a_id = next(s["id"] for s in sites if s["site_code"] == "KDC-SITE-A")
    site_b_id = next(s["id"] for s in sites if s["site_code"] == "KDC-SITE-B")

    # 3. Get supervisor user id (created in test_auth.py) and assign ONLY to Site A
    sup_token = get_token("sup.test1@kdc-dummy.in", "Supervisor@123")
    sup_headers = {"Authorization": f"Bearer {sup_token}"}
    sup_id = client.get("/api/v1/auth/me", headers=sup_headers).json()["id"]

    assign_res = client.post(
        f"/api/v1/sites/{site_a_id}/assign",
        json={"user_id": sup_id},
        headers=admin_headers,
    )
    assert assign_res.status_code == 201

    # 4. Supervisor CAN access Site A (200 OK)
    assert client.get(f"/api/v1/sites/{site_a_id}", headers=sup_headers).status_code == 200

    # 5. Supervisor CANNOT access Site B (403 Forbidden)
    assert client.get(f"/api/v1/sites/{site_b_id}", headers=sup_headers).status_code == 403
