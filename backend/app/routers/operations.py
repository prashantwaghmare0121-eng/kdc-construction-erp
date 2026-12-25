from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.permissions import (
    get_accessible_site_ids,
    get_current_user,
    require_roles,
    verify_site_access,
)
from app.database.connection import get_db
from app.models.material import ApprovalLog
from app.models.operations import Attendance, DailyProgressReport, SiteExpense, Worker
from app.models.user import User
from app.schemas.operations import (
    AttendanceCreate,
    AttendanceOut,
    DPRCreate,
    DPROut,
    SiteExpenseCreate,
    SiteExpenseOut,
    SiteExpenseReview,
    WorkerCreate,
    WorkerOut,
)

router = APIRouter(prefix="/api/v1/operations", tags=["Field Operations (DPR, Workforce & Expenses)"])

# --- DAILY PROGRESS REPORTS ---
@router.post(
    "/dpr",
    response_model=DPROut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "project_manager", "site_supervisor"))],
)
def submit_dpr(
    payload: DPRCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_site_access(db, current_user, payload.site_id)
    existing = (
        db.query(DailyProgressReport)
        .filter(
            DailyProgressReport.site_id == payload.site_id,
            DailyProgressReport.report_date == payload.report_date,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="DPR already submitted for this site on this date")

    dpr = DailyProgressReport(**payload.model_dump(), submitted_by=current_user.id)
    db.add(dpr)
    db.commit()
    db.refresh(dpr)
    return dpr

@router.get("/dpr", response_model=list[DPROut])
def list_dprs(
    site_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    allowed = get_accessible_site_ids(db, current_user)
    query = db.query(DailyProgressReport)
    if allowed is not None:
        query = query.filter(DailyProgressReport.site_id.in_(allowed))
    if site_id is not None:
        verify_site_access(db, current_user, site_id)
        query = query.filter(DailyProgressReport.site_id == site_id)
    return query.order_by(DailyProgressReport.report_date.desc()).all()

# --- WORKFORCE & ATTENDANCE ---
@router.post(
    "/workers",
    response_model=WorkerOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "project_manager", "site_supervisor"))],
)
def create_worker(
    payload: WorkerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_site_access(db, current_user, payload.site_id)
    if db.query(Worker).filter(Worker.worker_code == payload.worker_code).first():
        raise HTTPException(status_code=400, detail="Worker code already exists")
    worker = Worker(**payload.model_dump())
    db.add(worker)
    db.commit()
    db.refresh(worker)
    return worker

@router.get("/workers", response_model=list[WorkerOut])
def list_workers(
    site_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    allowed = get_accessible_site_ids(db, current_user)
    query = db.query(Worker).filter(Worker.is_active.is_(True))
    if allowed is not None:
        query = query.filter(Worker.site_id.in_(allowed))
    if site_id is not None:
        verify_site_access(db, current_user, site_id)
        query = query.filter(Worker.site_id == site_id)
    return query.order_by(Worker.full_name).all()

@router.post(
    "/attendance",
    response_model=AttendanceOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "project_manager", "site_supervisor"))],
)
def record_attendance(
    payload: AttendanceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    worker = db.query(Worker).filter(Worker.id == payload.worker_id).first()
    if not worker:
        raise HTTPException(status_code=404, detail="Worker not found")
    verify_site_access(db, current_user, worker.site_id)

    existing = (
        db.query(Attendance)
        .filter(
            Attendance.worker_id == payload.worker_id,
            Attendance.attendance_date == payload.attendance_date,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Attendance already recorded for this worker on this date")

    att = Attendance(
        **payload.model_dump(),
        site_id=worker.site_id,
        recorded_by=current_user.id,
    )
    db.add(att)
    db.commit()
    db.refresh(att)
    return att

# --- SITE EXPENSES ---
@router.post(
    "/expenses",
    response_model=SiteExpenseOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "project_manager", "site_supervisor"))],
)
def submit_site_expense(
    payload: SiteExpenseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_site_access(db, current_user, payload.site_id)
    exp = SiteExpense(**payload.model_dump(), submitted_by=current_user.id)
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp

@router.get("/expenses", response_model=list[SiteExpenseOut])
def list_site_expenses(
    site_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    allowed = get_accessible_site_ids(db, current_user)
    query = db.query(SiteExpense)
    if allowed is not None:
        query = query.filter(SiteExpense.site_id.in_(allowed))
    if site_id is not None:
        verify_site_access(db, current_user, site_id)
        query = query.filter(SiteExpense.site_id == site_id)
    return query.order_by(SiteExpense.id.desc()).all()

@router.post(
    "/expenses/{expense_id}/review",
    response_model=SiteExpenseOut,
    dependencies=[Depends(require_roles("super_admin", "management", "project_manager", "accounts"))],
)
def review_site_expense(
    expense_id: int,
    payload: SiteExpenseReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    exp = db.query(SiteExpense).filter(SiteExpense.id == expense_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Site expense not found")

    exp.approval_status = payload.status
    exp.approved_by = current_user.id
    db.add(
        ApprovalLog(
            entity_type="expense",
            entity_id=exp.id,
            action=payload.status,
            acted_by=current_user.id,
            comments=payload.comments,
        )
    )
    db.commit()
    db.refresh(exp)
    return exp
