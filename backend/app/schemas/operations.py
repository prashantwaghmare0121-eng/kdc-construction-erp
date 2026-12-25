from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field

AttendanceStatus = Literal["present", "absent", "half_day"]
ExpenseApprovalStatus = Literal["approved", "rejected", "paid"]

class DPRCreate(BaseModel):
    site_id: int
    report_date: date
    work_completed: str = Field(..., min_length=5)
    work_planned: str | None = None
    workforce_count: int = Field(default=0, ge=0)
    equipment_used: str | None = None
    delays_or_issues: str | None = None
    safety_incidents: str | None = None

class DPROut(BaseModel):
    id: int
    site_id: int
    report_date: date
    work_completed: str
    work_planned: str | None
    workforce_count: int
    equipment_used: str | None
    delays_or_issues: str | None
    safety_incidents: str | None
    submitted_by: int
    created_at: datetime

    model_config = {"from_attributes": True}

class WorkerCreate(BaseModel):
    worker_code: str = Field(..., min_length=2, max_length=30, examples=["WRK-001"])
    full_name: str = Field(..., min_length=2, max_length=120, examples=["Suresh Yadav"])
    site_id: int
    contractor_name: str | None = Field(default=None, examples=["Sharma Labour Contractors"])
    job_category: str = Field(..., examples=["Mason"])
    daily_wage: Decimal = Field(default=Decimal("0.00"), ge=0)

class WorkerOut(BaseModel):
    id: int
    worker_code: str
    full_name: str
    site_id: int
    contractor_name: str | None
    job_category: str
    daily_wage: Decimal
    is_active: bool

    model_config = {"from_attributes": True}

class AttendanceCreate(BaseModel):
    worker_id: int
    attendance_date: date
    status: AttendanceStatus = "present"
    overtime_hours: Decimal = Field(default=Decimal("0.0"), ge=0, le=16)
    remarks: str | None = None

class AttendanceOut(BaseModel):
    id: int
    worker_id: int
    site_id: int
    attendance_date: date
    status: str
    overtime_hours: Decimal
    remarks: str | None

    model_config = {"from_attributes": True}

class SiteExpenseCreate(BaseModel):
    site_id: int
    category: str = Field(..., examples=["unloading"])
    amount: Decimal = Field(..., gt=0, examples=["1500.00"])
    expense_date: date
    description: str = Field(..., min_length=3)

class SiteExpenseReview(BaseModel):
    status: ExpenseApprovalStatus
    comments: str | None = None

class SiteExpenseOut(BaseModel):
    id: int
    site_id: int
    category: str
    amount: Decimal
    expense_date: date
    description: str
    approval_status: str
    submitted_by: int
    approved_by: int | None
    created_at: datetime

    model_config = {"from_attributes": True}
