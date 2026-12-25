import csv
import io
from decimal import Decimal
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.permissions import require_roles
from app.database.connection import get_db
from app.models.material import ApprovalLog
from app.models.operations import SiteExpense
from app.models.procurement import PurchaseOrder
from app.models.project import Site

router = APIRouter(prefix="/api/v1/reports", tags=["Reports, Exports & Audit Logs"])

@router.get(
    "/expenditure/summary",
    dependencies=[Depends(require_roles("super_admin", "management", "accounts", "project_manager"))],
)
def get_site_expenditure_summary(db: Session = Depends(get_db)):
    sites = db.query(Site).all()
    report = []
    for s in sites:
        po_spend = (
            db.query(func.coalesce(func.sum(PurchaseOrder.total_amount), Decimal("0.00")))
            .filter(PurchaseOrder.site_id == s.id, PurchaseOrder.status != "cancelled")
            .scalar()
        )
        expense_spend = (
            db.query(func.coalesce(func.sum(SiteExpense.amount), Decimal("0.00")))
            .filter(SiteExpense.site_id == s.id, SiteExpense.approval_status.in_(["approved", "paid"]))
            .scalar()
        )
        report.append(
            {
                "site_id": s.id,
                "site_code": s.site_code,
                "site_name": s.name,
                "procurement_spend": str(po_spend),
                "approved_site_expenses": str(expense_spend),
                "total_expenditure": str(po_spend + expense_spend),
            }
        )
    return report

@router.get(
    "/expenditure/export.csv",
    dependencies=[Depends(require_roles("super_admin", "management", "accounts"))],
)
def export_expenditure_csv(db: Session = Depends(get_db)):
    rows = get_site_expenditure_summary(db)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Site Code", "Site Name", "Procurement Spend (INR)", "Approved Site Expenses (INR)", "Total Expenditure (INR)"])
    for r in rows:
        writer.writerow([
            r["site_code"],
            r["site_name"],
            r["procurement_spend"],
            r["approved_site_expenses"],
            r["total_expenditure"],
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=kdc_site_expenditure_report.csv"},
    )

@router.get(
    "/audit-logs",
    dependencies=[Depends(require_roles("super_admin", "management", "accounts"))],
)
def list_approval_audit_logs(db: Session = Depends(get_db)):
    logs = db.query(ApprovalLog).order_by(ApprovalLog.id.desc()).limit(50).all()
    return [
        {
            "id": log.id,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "action": log.action,
            "acted_by": log.acted_by,
            "comments": log.comments,
            "created_at": log.created_at,
        }
        for log in logs
    ]
