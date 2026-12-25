from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field

ProjectType = Literal["residential", "villa", "bungalow", "commercial", "other"]
ProjectStatus = Literal[
    "planning",
    "not_started",
    "in_progress",
    "on_hold",
    "delayed",
    "completed",
    "cancelled",
]

class ProjectCreate(BaseModel):
    project_code: str = Field(..., min_length=3, max_length=30, examples=["KDC-PRJ-001"])
    name: str = Field(..., min_length=3, max_length=150, examples=["Konark Emerald Villas"])
    project_type: ProjectType = "residential"
    state: str = Field(..., min_length=2, max_length=80, examples=["Maharashtra"])
    city: str = Field(..., min_length=2, max_length=80, examples=["Kalyan"])
    address: str = Field(..., min_length=5, examples=["Plot 14, Nilaje Road, Kalyan, Maharashtra"])
    start_date: date | None = None
    expected_end_date: date | None = None
    estimated_budget: Decimal = Field(default=Decimal("0.00"), ge=0)
    status: ProjectStatus = "planning"
    progress_percent: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    project_manager_id: int | None = None
    description: str | None = None

class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=150)
    status: ProjectStatus | None = None
    progress_percent: Decimal | None = Field(default=None, ge=0, le=100)
    estimated_budget: Decimal | None = Field(default=None, ge=0)
    project_manager_id: int | None = None
    actual_end_date: date | None = None
    description: str | None = None

class SiteOut(BaseModel):
    id: int
    project_id: int
    site_code: str
    name: str
    location_address: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}

class ProjectOut(BaseModel):
    id: int
    project_code: str
    name: str
    project_type: str
    state: str
    city: str
    address: str
    start_date: date | None
    expected_end_date: date | None
    actual_end_date: date | None
    estimated_budget: Decimal
    status: str
    progress_percent: Decimal
    project_manager_id: int | None
    description: str | None
    created_at: datetime
    sites: list[SiteOut] = []

    model_config = {"from_attributes": True}

class SiteCreate(BaseModel):
    project_id: int
    site_code: str = Field(..., min_length=3, max_length=30, examples=["KDC-SITE-001"])
    name: str = Field(..., min_length=3, max_length=150, examples=["Tower A & Clubhouse Site"])
    location_address: str = Field(..., min_length=5)

class SiteAssignRequest(BaseModel):
    user_id: int

class SiteAssignmentOut(BaseModel):
    id: int
    user_id: int
    site_id: int
    assigned_at: datetime

    model_config = {"from_attributes": True}
