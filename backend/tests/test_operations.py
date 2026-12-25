from datetime import date
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def get_token(email: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]

def test_dpr_attendance_and_site_expense_workflow():
    admin_headers = {"Authorization": f"Bearer {get_token('admin@kdc-dummy.in', 'Admin@1234')}"}
    sup_headers = {"Authorization": f"Bearer {get_token('sup.test1@kdc-dummy.in', 'Supervisor@123')}"}

    sites = client.get("/api/v1/sites", headers=admin_headers).json()
    site_a_id = next(s["id"] for s in sites if s["site_code"] == "KDC-SITE-A")

    # 1. Supervisor submits DPR (201 on first run, 400 if already submitted today)
    dpr_res = client.post(
        "/api/v1/operations/dpr",
        json={
            "site_id": site_a_id,
            "report_date": str(date.today()),
            "work_completed": "Completed foundation PCC and column reinforcement",
            "work_planned": "Column shuttering tomorrow",
            "workforce_count": 18,
            "equipment_used": "1 Concrete Mixer, 2 Vibrators",
        },
        headers=sup_headers,
    )
    assert dpr_res.status_code in (201, 400)

    # 2. Supervisor registers worker & marks attendance
    client.post(
        "/api/v1/operations/workers",
        json={
            "worker_code": "WRK-TEST-01",
            "full_name": "Ramesh Patil (Dummy)",
            "site_id": site_a_id,
            "job_category": "Mason",
            "daily_wage": "850.00",
        },
        headers=sup_headers,
    )
    workers = client.get("/api/v1/operations/workers", headers=sup_headers).json()
    worker_id = next(w["id"] for w in workers if w["worker_code"] == "WRK-TEST-01")

    att_res = client.post(
        "/api/v1/operations/attendance",
        json={
            "worker_id": worker_id,
            "attendance_date": str(date.today()),
            "status": "present",
            "overtime_hours": "2.0",
        },
        headers=sup_headers,
    )
    assert att_res.status_code in (201, 400)

    # 3. Supervisor submits site expense & Management approves it
    exp_res = client.post(
        "/api/v1/operations/expenses",
        json={
            "site_id": site_a_id,
            "category": "unloading",
            "amount": "1200.00",
            "expense_date": str(date.today()),
            "description": "Cement truck unloading labour charges",
        },
        headers=sup_headers,
    )
    assert exp_res.status_code == 201
    exp_id = exp_res.json()["id"]

    rev_res = client.post(
        f"/api/v1/operations/expenses/{exp_id}/review",
        json={"status": "approved", "comments": "Verified unloading slip"},
        headers=admin_headers,
    )
    assert rev_res.status_code == 200
    assert rev_res.json()["approval_status"] == "approved"
