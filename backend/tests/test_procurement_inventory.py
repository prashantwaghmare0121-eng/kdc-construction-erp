from datetime import date
from decimal import Decimal
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def get_token(email: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]

def test_po_delivery_shortage_consumption_and_transfer():
    admin_headers = {"Authorization": f"Bearer {get_token('admin@kdc-dummy.in', 'Admin@1234')}"}
    sup_headers = {"Authorization": f"Bearer {get_token('sup.test1@kdc-dummy.in', 'Supervisor@123')}"}

    # 1. Create Supplier (idempotent)
    client.post(
        "/api/v1/procurement/suppliers",
        json={
            "supplier_code": "SUP-BALAJI-01",
            "name": "Balaji Traders (Dummy)",
            "phone": "+91-9820012345",
        },
        headers=admin_headers,
    )
    suppliers = client.get("/api/v1/procurement/suppliers", headers=admin_headers).json()
    supplier_id = next(s["id"] for s in suppliers if s["supplier_code"] == "SUP-BALAJI-01")

    sites = client.get("/api/v1/sites", headers=admin_headers).json()
    site_a_id = next(s["id"] for s in sites if s["site_code"] == "KDC-SITE-A")
    site_b_id = next(s["id"] for s in sites if s["site_code"] == "KDC-SITE-B")

    mats = client.get("/api/v1/materials", headers=admin_headers).json()
    cement_id = next(m["id"] for m in mats if m["material_code"] == "MAT-CEM-01")

    # Baseline Site A stock before test
    inv_before = client.get(f"/api/v1/inventory/site/{site_a_id}", headers=admin_headers).json()
    base_qty = Decimal(next((i["available_qty"] for i in inv_before if i["material_id"] == cement_id), "0.000"))

    # 2. Create PO for 90 bags of cement
    po_res = client.post(
        "/api/v1/procurement/purchase-orders",
        json={
            "supplier_id": supplier_id,
            "site_id": site_a_id,
            "items": [{"material_id": cement_id, "ordered_qty": "90.000", "unit_price": "390.00"}],
        },
        headers=admin_headers,
    )
    assert po_res.status_code == 201
    po_data = po_res.json()
    po_id = po_data["id"]
    po_item_id = po_data["items"][0]["id"]

    # 3. Supervisor confirms delivery: 90 dispatched, 85 accepted, 5 shortage!
    del_res = client.post(
        "/api/v1/procurement/deliveries",
        json={
            "po_id": po_id,
            "challan_number": "CH-9981",
            "received_date": str(date.today()),
            "discrepancy_notes": "5 bags short on truck",
            "items": [
                {
                    "po_item_id": po_item_id,
                    "dispatched_qty": "90.000",
                    "accepted_qty": "85.000",
                    "shortage_qty": "5.000",
                }
            ],
        },
        headers=sup_headers,
    )
    assert del_res.status_code == 201
    assert del_res.json()["has_discrepancy"] is True

    # 4. Supervisor consumes 60 bags -> net increase should be +25 bags
    cons_res = client.post(
        "/api/v1/inventory/consume",
        json={"site_id": site_a_id, "material_id": cement_id, "consumed_qty": "60.000", "remarks": "Slab work"},
        headers=sup_headers,
    )
    assert cons_res.status_code == 200
    assert Decimal(cons_res.json()["available_qty"]) == base_qty + Decimal("25.000")

    # 5. Inter-site transfer: move 10 bags from Site A to Site B
    trf_res = client.post(
        "/api/v1/inventory/transfers",
        json={
            "from_site_id": site_a_id,
            "to_site_id": site_b_id,
            "material_id": cement_id,
            "quantity": "10.000",
            "remarks": "Urgent plastering at Site B",
        },
        headers=sup_headers,
    )
    assert trf_res.status_code == 201
    trf_id = trf_res.json()["id"]

    comp_res = client.post(f"/api/v1/inventory/transfers/{trf_id}/complete", headers=admin_headers)
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "completed"
