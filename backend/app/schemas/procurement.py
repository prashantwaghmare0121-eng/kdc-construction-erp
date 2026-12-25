from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, Field

class SupplierCreate(BaseModel):
    supplier_code: str = Field(..., min_length=2, max_length=30, examples=["SUP-001"])
    name: str = Field(..., min_length=2, max_length=150, examples=["Shree Balaji Building Materials"])
    contact_person: str | None = None
    phone: str = Field(..., min_length=7, max_length=20, examples=["+91-9820011223"])
    email: str | None = None
    gst_number: str | None = Field(default=None, max_length=25)
    address: str | None = None

class SupplierOut(BaseModel):
    id: int
    supplier_code: str
    name: str
    contact_person: str | None
    phone: str
    email: str | None
    gst_number: str | None
    is_active: bool

    model_config = {"from_attributes": True}

class POItemCreate(BaseModel):
    material_id: int
    ordered_qty: Decimal = Field(..., gt=0, examples=["90.000"])
    unit_price: Decimal = Field(..., gt=0, examples=["390.00"])

class POCreate(BaseModel):
    supplier_id: int
    site_id: int
    material_request_id: int | None = None
    notes: str | None = None
    items: list[POItemCreate] = Field(..., min_length=1)

class POItemOut(BaseModel):
    id: int
    material_id: int
    ordered_qty: Decimal
    unit_price: Decimal
    dispatched_qty: Decimal
    received_qty: Decimal

    model_config = {"from_attributes": True}

class POOut(BaseModel):
    id: int
    po_number: str
    supplier_id: int
    site_id: int
    material_request_id: int | None
    status: str
    total_amount: Decimal
    notes: str | None
    created_at: datetime
    items: list[POItemOut] = []

    model_config = {"from_attributes": True}

class DeliveryItemInput(BaseModel):
    po_item_id: int
    dispatched_qty: Decimal = Field(..., ge=0)
    accepted_qty: Decimal = Field(..., ge=0)
    damaged_qty: Decimal = Field(default=Decimal("0.000"), ge=0)
    shortage_qty: Decimal = Field(default=Decimal("0.000"), ge=0)
    remarks: str | None = None

class DeliveryCreate(BaseModel):
    po_id: int
    challan_number: str | None = None
    received_date: date
    discrepancy_notes: str | None = None
    items: list[DeliveryItemInput] = Field(..., min_length=1)

class DeliveryItemOut(BaseModel):
    id: int
    po_item_id: int
    material_id: int
    dispatched_qty: Decimal
    accepted_qty: Decimal
    damaged_qty: Decimal
    shortage_qty: Decimal
    remarks: str | None

    model_config = {"from_attributes": True}

class DeliveryOut(BaseModel):
    id: int
    delivery_number: str
    po_id: int
    site_id: int
    challan_number: str | None
    received_date: date
    has_discrepancy: bool
    discrepancy_notes: str | None
    items: list[DeliveryItemOut] = []

    model_config = {"from_attributes": True}

class SiteInventoryOut(BaseModel):
    id: int
    site_id: int
    material_id: int
    available_qty: Decimal
    damaged_qty: Decimal
    min_stock_level: Decimal
    storage_location: str | None
    last_updated_at: datetime

    model_config = {"from_attributes": True}

class ConsumptionCreate(BaseModel):
    site_id: int
    material_id: int
    consumed_qty: Decimal = Field(..., gt=0)
    remarks: str | None = None

class InventoryTransactionOut(BaseModel):
    id: int
    site_id: int
    material_id: int
    transaction_type: str
    quantity_change: Decimal
    balance_after: Decimal
    reference_type: str | None
    reference_id: int | None
    remarks: str | None
    performed_by: int
    created_at: datetime

    model_config = {"from_attributes": True}

class TransferCreate(BaseModel):
    from_site_id: int
    to_site_id: int
    material_id: int
    quantity: Decimal = Field(..., gt=0)
    remarks: str | None = None

class TransferOut(BaseModel):
    id: int
    transfer_number: str
    from_site_id: int
    to_site_id: int
    material_id: int
    quantity: Decimal
    status: str
    remarks: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
