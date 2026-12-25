from datetime import datetime, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.permissions import get_current_user, require_roles, verify_site_access
from app.database.connection import get_db
from app.models.material import Material
from app.models.procurement import (
    Delivery,
    DeliveryItem,
    PurchaseOrder,
    PurchaseOrderItem,
    Supplier,
)
from app.models.project import Site
from app.models.user import User
from app.schemas.procurement import (
    DeliveryCreate,
    DeliveryOut,
    POCreate,
    POOut,
    SupplierCreate,
    SupplierOut,
)
from app.services.inventory_service import record_stock_movement

router = APIRouter(prefix="/api/v1/procurement", tags=["Suppliers, Procurement & Deliveries"])

def _next_code(db: Session, model, prefix: str) -> str:
    year = datetime.now(timezone.utc).year
    count = db.query(func.count(model.id)).scalar() or 0
    return f"{prefix}-{year}-{count + 1:04d}"

@router.post(
    "/suppliers",
    response_model=SupplierOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "management", "procurement_manager"))],
)
def create_supplier(payload: SupplierCreate, db: Session = Depends(get_db)):
    if db.query(Supplier).filter(Supplier.supplier_code == payload.supplier_code).first():
        raise HTTPException(status_code=400, detail="Supplier code already exists")
    sup = Supplier(**payload.model_dump())
    db.add(sup)
    db.commit()
    db.refresh(sup)
    return sup

@router.get("/suppliers", response_model=list[SupplierOut])
def list_suppliers(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(Supplier).filter(Supplier.is_active.is_(True)).order_by(Supplier.name).all()

@router.post(
    "/purchase-orders",
    response_model=POOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "management", "procurement_manager"))],
)
def create_purchase_order(
    payload: POCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not db.query(Supplier).filter(Supplier.id == payload.supplier_id).first():
        raise HTTPException(status_code=404, detail="Supplier not found")
    if not db.query(Site).filter(Site.id == payload.site_id).first():
        raise HTTPException(status_code=404, detail="Destination site not found")

    total = Decimal("0.00")
    po = PurchaseOrder(
        po_number=_next_code(db, PurchaseOrder, "PO"),
        supplier_id=payload.supplier_id,
        site_id=payload.site_id,
        material_request_id=payload.material_request_id,
        status="approved",
        notes=payload.notes,
        created_by=current_user.id,
    )
    db.add(po)
    db.flush()

    for item in payload.items:
        if not db.query(Material).filter(Material.id == item.material_id).first():
            raise HTTPException(status_code=404, detail=f"Material ID {item.material_id} not found")
        total += item.ordered_qty * item.unit_price
        db.add(
            PurchaseOrderItem(
                po_id=po.id,
                material_id=item.material_id,
                ordered_qty=item.ordered_qty,
                unit_price=item.unit_price,
            )
        )

    po.total_amount = total
    db.commit()
    return (
        db.query(PurchaseOrder)
        .options(joinedload(PurchaseOrder.items))
        .filter(PurchaseOrder.id == po.id)
        .first()
    )

@router.get("/purchase-orders", response_model=list[POOut])
def list_purchase_orders(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return (
        db.query(PurchaseOrder)
        .options(joinedload(PurchaseOrder.items))
        .order_by(PurchaseOrder.id.desc())
        .all()
    )

@router.post(
    "/deliveries",
    response_model=DeliveryOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "site_supervisor", "inventory_manager"))],
)
def record_delivery(
    payload: DeliveryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    po = (
        db.query(PurchaseOrder)
        .options(joinedload(PurchaseOrder.items))
        .filter(PurchaseOrder.id == payload.po_id)
        .first()
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")

    # Site supervisor can only confirm deliveries for their assigned site
    verify_site_access(db, current_user, po.site_id)

    po_items_map = {item.id: item for item in po.items}
    has_discrepancy = False

    delivery = Delivery(
        delivery_number=_next_code(db, Delivery, "DEL"),
        po_id=po.id,
        site_id=po.site_id,
        challan_number=payload.challan_number,
        received_by=current_user.id,
        received_date=payload.received_date,
        discrepancy_notes=payload.discrepancy_notes,
    )
    db.add(delivery)
    db.flush()

    for line in payload.items:
        po_item = po_items_map.get(line.po_item_id)
        if not po_item:
            raise HTTPException(status_code=400, detail=f"PO item {line.po_item_id} does not belong to PO {po.id}")

        if line.shortage_qty > Decimal("0.000") or line.damaged_qty > Decimal("0.000"):
            has_discrepancy = True

        po_item.dispatched_qty += line.dispatched_qty
        po_item.received_qty += line.accepted_qty

        db.add(
            DeliveryItem(
                delivery_id=delivery.id,
                po_item_id=po_item.id,
                material_id=po_item.material_id,
                dispatched_qty=line.dispatched_qty,
                accepted_qty=line.accepted_qty,
                damaged_qty=line.damaged_qty,
                shortage_qty=line.shortage_qty,
                remarks=line.remarks,
            )
        )

        # Update site usable inventory ONLY with accepted_qty
        record_stock_movement(
            db,
            site_id=po.site_id,
            material_id=po_item.material_id,
            transaction_type="receipt",
            quantity_delta=line.accepted_qty,
            damaged_delta=line.damaged_qty,
            reference_type="delivery",
            reference_id=delivery.id,
            remarks=f"Delivery {delivery.delivery_number} against {po.po_number}",
            performed_by=current_user.id,
        )

    delivery.has_discrepancy = has_discrepancy
    all_fulfilled = all(i.received_qty >= i.ordered_qty for i in po.items)
    po.status = "delivered" if all_fulfilled else "partially_delivered"

    db.commit()
    return (
        db.query(Delivery)
        .options(joinedload(Delivery.items))
        .filter(Delivery.id == delivery.id)
        .first()
    )
