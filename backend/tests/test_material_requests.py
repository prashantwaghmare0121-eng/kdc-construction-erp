from datetime import date, timedelta
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def get_token(email: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]

def test_material_request_and_partial_approval_workflow():
    admin_headers = {"Authorization": f"Bearer {get_token('admin@kdc-dummy.in', 'Admin@1234')}"}
    sup_headers = {"Authorization": f"Bearer {get_token('sup.test1@kdc-dummy.in', 'Supervisor@123')}"}

    # 1. Admin creates Cement category & material (idempotent)
    cat_res = client.post(
        "/api/v1/materials/categories",
        json={"name": "Cement", "description": "Structural binding materials"},
        headers=admin_headers,
    )
    cats = client.get("/api/v1/materials/categories", headers=admin_headers).json()
    cat_id = next(c["id"] for c in cats if c["name"] == "Cement")

    client.post(
        "/api/v1/materials",
        json={
            "material_code": "MAT-CEM-01",
            "name": "OPC 53 Grade Cement",
            "category_id": cat_id,
            "unit": "bags",
        },
        headers=admin_headers,
    )
    mats = client.get("/api/v1/materials", headers=admin_headers).json()
    cement_id = next(m["id"] for m in mats if m["material_code"] == "MAT-CEM-01")

    # 2. Get Site A & Site B created in test_projects_sites.py
    sites = client.get("/api/v1/sites", headers=admin_headers).json()
    site_a_id = next(s["id"] for s in sites if s["site_code"] == "KDC-SITE-A")
    site_b_id = next(s["id"] for s in sites if s["site_code"] == "KDC-SITE-B")

    # 3. Supervisor CANNOT raise request for unassigned Site B -> 403 Forbidden
    unauth_req = client.post(
        "/api/v1/material-requests",
        json={
            "site_id": site_b_id,
            "required_by_date": str(date.today() + timedelta(days=5)),
            "priority": "high",
            "items": [{"material_id": cement_id, "requested_qty": "100.000"}],
        },
        headers=sup_headers,
    )
    assert unauth_req.status_code == 403

    # 4. Supervisor raises request for 100 bags of cement on assigned Site A -> 201 Created
    req_res = client.post(
        "/api/v1/material-requests",
        json={
            "site_id": site_a_id,
            "required_by_date": str(date.today() + timedelta(days=5)),
            "priority": "high",
            "purpose_notes": "First floor slab casting",
            "items": [{"material_id": cement_id, "requested_qty": "100.000", "remarks": "Urgent slab"}],
        },
        headers=sup_headers,
    )
    assert req_res.status_code == 201
    req_data = req_res.json()
    req_id = req_data["id"]
    item_id = req_data["items"][0]["id"]

    # 5. Admin approves PARTIAL quantity: 90 bags out of 100 requested
    review_res = client.post(
        f"/api/v1/material-requests/{req_id}/review",
        json={
            "decision": "partially_approved",
            "comments": "10 bags available in site buffer; approving 90 bags",
            "item_decisions": [{"item_id": item_id, "approved_qty": "90.000"}],
        },
        headers=admin_headers,
    )
    assert review_res.status_code == 200
    reviewed = review_res.json()
    assert reviewed["status"] == "partially_approved"
    # Verify original requested_qty (100.000) is preserved alongside approved_qty (90.000)
    assert reviewed["items"][0]["requested_qty"] == "100.000"
    assert reviewed["items"][0]["approved_qty"] == "90.000"
