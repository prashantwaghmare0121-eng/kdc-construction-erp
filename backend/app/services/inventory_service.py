from datetime import datetime, timezone
from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models.procurement import InventoryTransaction, SiteInventory

def record_stock_movement(
    db: Session,
    *,
    site_id: int,
    material_id: int,
    transaction_type: str,
    quantity_delta: Decimal,
    damaged_delta: Decimal = Decimal("0.000"),
    reference_type: str | None = None,
    reference_id: int | None = None,
    remarks: str | None = None,
    performed_by: int,
) -> SiteInventory:
    """Atomically updates site inventory and writes an immutable ledger transaction."""
    inv = (
        db.query(SiteInventory)
        .filter(SiteInventory.site_id == site_id, SiteInventory.material_id == material_id)
        .first()
    )
    if not inv:
        inv = SiteInventory(
            site_id=site_id,
            material_id=material_id,
            available_qty=Decimal("0.000"),
            damaged_qty=Decimal("0.000"),
        )
        db.add(inv)
        db.flush()

    new_balance = inv.available_qty + quantity_delta
    if new_balance < Decimal("0.000"):
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient usable stock (available: {inv.available_qty}, requested reduction: {abs(quantity_delta)})",
        )

    inv.available_qty = new_balance
    inv.damaged_qty = inv.damaged_qty + damaged_delta
    inv.last_updated_at = datetime.now(timezone.utc)

    ledger_entry = InventoryTransaction(
        site_id=site_id,
        material_id=material_id,
        transaction_type=transaction_type,
        quantity_change=quantity_delta,
        balance_after=new_balance,
        reference_type=reference_type,
        reference_id=reference_id,
        remarks=remarks,
        performed_by=performed_by,
    )
    db.add(ledger_entry)
    return inv
