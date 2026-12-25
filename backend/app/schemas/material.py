from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field

MaterialUnit = Literal["bags", "kg", "tonnes", "cft", "cum", "pieces", "litres", "units"]
RequestPriority = Literal["low", "medium", "high", "urgent"]
ReviewDecision = Literal["approved", "partially_approved", "rejected", "clarification_needed"]

class MaterialCategoryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80, examples=["Cement"])
    description: str | None = None

class MaterialCategoryOut(BaseModel):
    id: int
    name: str
    description: str | None

    model_config = {"from_attributes": True}

class MaterialCreate(BaseModel):
    material_code: str = Field(..., min_length=2, max_length=30, examples=["MAT-CEM-OPC53"])
    name: str = Field(..., min_length=2, max_length=150, examples=["OPC 53 Grade Cement (50kg Bag)"])
    category_id: int
    unit: MaterialUnit = "bags"
    specifications: str | None = Field(default=None, examples=["IS 12269 compliant, 50kg bag"])

class MaterialOut(BaseModel):
    id: int
    material_code: str
    name: str
    category_id: int
    unit: str
    specifications: str | None
    is_active: bool

    model_config = {"from_attributes": True}

class MaterialRequestItemCreate(BaseModel):
    material_id: int
    requested_qty: Decimal = Field(..., gt=0, examples=["100.000"])
    remarks: str | None = Field(default=None, examples=["Slab casting for 2nd floor"])

class MaterialRequestCreate(BaseModel):
    site_id: int
    required_by_date: date
    priority: RequestPriority = "medium"
    purpose_notes: str | None = None
    items: list[MaterialRequestItemCreate] = Field(..., min_length=1)

class MaterialRequestItemOut(BaseModel):
    id: int
    material_id: int
    requested_qty: Decimal
    approved_qty: Decimal | None
    item_status: str
    remarks: str | None
    material: MaterialOut | None = None

    model_config = {"from_attributes": True}

class MaterialRequestOut(BaseModel):
    id: int
    request_number: str
    site_id: int
    requested_by: int
    required_by_date: date
    priority: str
    status: str
    purpose_notes: str | None
    created_at: datetime
    items: list[MaterialRequestItemOut] = []

    model_config = {"from_attributes": True}

class ItemApprovalDecision(BaseModel):
    item_id: int
    approved_qty: Decimal = Field(..., ge=0)
    remarks: str | None = None

class MaterialRequestReview(BaseModel):
    decision: ReviewDecision
    comments: str | None = None
    item_decisions: list[ItemApprovalDecision] = []

class ConsolidatedMaterialDemand(BaseModel):
    material_id: int
    material_code: str
    material_name: str
    unit: str
    total_requested_qty: Decimal
    total_approved_qty: Decimal
    request_count: int
