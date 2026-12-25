from datetime import datetime, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user, require_roles, verify_site_access
from app.database.connection import get_db
from app.models.material import Material
from app.models.procurement import InventoryTransaction, MaterialTransfer, SiteInventory
from app.models.project import Site
from app.models.user import User
from app.schemas.procurement import (
    ConsumptionCreate,
    InventoryTransactionOut,
    SiteInventoryOut,
    TransferCreate,
    TransferOut,
)
from app.services.inventory_service import record_stock_movement

router = APIRouter(prefix="/api/v1/inventory", tags=["Site Inventory & Transfers"])

@router.get("/site/{site_id}", response_model=list[SiteInventoryOut])
def get_site_inventory(
    site_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_site_access(db, current_user, site_id)
    return db.query(SiteInventory).filter(SiteInventory.site_id == site_id).all()

@router.get("/site/{site_id}/transactions", response_model=list[InventoryTransactionOut])
def get_site_inventory_ledger(
    site_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_site_access(db, current_user, site_id)
    return (
        db.query(InventoryTransaction)
        .filter(InventoryTransaction.site_id == site_id)
        .order_by(InventoryTransaction.id.desc())
        .all()
    )

@router.post(
    "/consume",
    response_model=SiteInventoryOut,
    dependencies=[Depends(require_roles("super_admin", "site_supervisor", "inventory_manager"))],
)
def record_material_consumption(
    payload: ConsumptionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_site_access(db, current_user, payload.site_id)
    inv = record_stock_movement(
        db,
        site_id=payload.site_id,
        material_id=payload.material_id,
        transaction_type="consumption",
        quantity_delta=-Decimal(payload.consumed_qty),
        reference_type="consumption",
        remarks=payload.remarks or "Site material consumption",
        performed_by=current_user.id,
    )
    db.commit()
    db.refresh(inv)
    return inv

@router.post(
    "/transfers",
    response_model=TransferOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "management", "project_manager", "site_supervisor", "inventory_manager"))],
)
def request_inter_site_transfer(
    payload: TransferCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.from_site_id == payload.to_site_id:
        raise HTTPException(status_code=400, detail="Source and destination sites must be different")
    if not db.query(Site).filter(Site.id == payload.from_site_id).first():
        raise HTTPException(status_code=404, detail="Source site not found")
    if not db.query(Site).filter(Site.id == payload.to_site_id).first():
        raise HTTPException(status_code=404, detail="Destination site not found")
    if not db.query(Material).filter(Material.id == payload.material_id).first():
        raise HTTPException(status_code=404, detail="Material not found")

    year = datetime.now(timezone.utc).year
    count = db.query(func.count(MaterialTransfer.id)).scalar() or 0
    transfer = MaterialTransfer(
        transfer_number=f"TRF-{year}-{count + 1:04d}",
        from_site_id=payload.from_site_id,
        to_site_id=payload.to_site_id,
        material_id=payload.material_id,
        quantity=payload.quantity,
        status="requested",
        remarks=payload.remarks,
        requested_by=current_user.id,
    )
    db.add(transfer)
    db.commit()
    db.refresh(transfer)
    return transfer

@router.post(
    "/transfers/{transfer_id}/complete",
    response_model=TransferOut,
    dependencies=[Depends(require_roles("super_admin", "management", "inventory_manager"))],
)
def approve_and_complete_transfer(
    transfer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transfer = db.query(MaterialTransfer).filter(MaterialTransfer.id == transfer_id).first()
    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer request not found")
    if transfer.status != "requested":
        raise HTTPException(status_code=400, detail=f"Cannot complete transfer in '{transfer.status}' status")

    # Atomically deduct from source site and credit destination site
    record_stock_movement(
        db,
        site_id=transfer.from_site_id,
        material_id=transfer.material_id,
        transaction_type="transfer_out",
        quantity_delta=-transfer.quantity,
        reference_type="transfer",
        reference_id=transfer.id,
        remarks=f"Transfer {transfer.transfer_number} out to site {transfer.to_site_id}",
        performed_by=current_user.id,
    )
    record_stock_movement(
        db,
        site_id=transfer.to_site_id,
        material_id=transfer.material_id,
        transaction_type="transfer_in",
        quantity_delta=transfer.quantity,
        reference_type="transfer",
        reference_id=transfer.id,
        remarks=f"Transfer {transfer.transfer_number} in from site {transfer.from_site_id}",
        performed_by=current_user.id,
    )

    transfer.status = "completed"
    transfer.approved_by = current_user.id
    db.commit()
    db.refresh(transfer)
    return transfer
