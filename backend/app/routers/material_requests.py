from datetime import datetime, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.permissions import (
    get_accessible_site_ids,
    get_current_user,
    require_roles,
    verify_site_access,
)
from app.database.connection import get_db
from app.models.material import (
    ApprovalLog,
    Material,
    MaterialRequest,
    MaterialRequestItem,
)
from app.models.user import User
from app.schemas.material import (
    ConsolidatedMaterialDemand,
    MaterialRequestCreate,
    MaterialRequestOut,
    MaterialRequestReview,
)

router = APIRouter(prefix="/api/v1/material-requests", tags=["Material Requests"])

def _generate_request_number(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    count = db.query(func.count(MaterialRequest.id)).scalar() or 0
    return f"MR-{year}-{count + 1:04d}"

@router.post(
    "",
    response_model=MaterialRequestOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "project_manager", "site_supervisor"))],
)
def create_material_request(
    payload: MaterialRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Enforce site-level permission: supervisor can only request for their assigned site
    verify_site_access(db, current_user, payload.site_id)

    for item in payload.items:
        mat = db.query(Material).filter(Material.id == item.material_id, Material.is_active.is_(True)).first()
        if not mat:
            raise HTTPException(status_code=404, detail=f"Material ID {item.material_id} not found or inactive")

    req = MaterialRequest(
        request_number=_generate_request_number(db),
        site_id=payload.site_id,
        requested_by=current_user.id,
        required_by_date=payload.required_by_date,
        priority=payload.priority,
        status="submitted",
        purpose_notes=payload.purpose_notes,
    )
    db.add(req)
    db.flush()

    for item in payload.items:
        db.add(
            MaterialRequestItem(
                request_id=req.id,
                material_id=item.material_id,
                requested_qty=item.requested_qty,
                remarks=item.remarks,
            )
        )

    db.commit()
    return (
        db.query(MaterialRequest)
        .options(joinedload(MaterialRequest.items).joinedload(MaterialRequestItem.material))
        .filter(MaterialRequest.id == req.id)
        .first()
    )

@router.get("", response_model=list[MaterialRequestOut])
def list_material_requests(
    site_id: int | None = None,
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    allowed_site_ids = get_accessible_site_ids(db, current_user)
    query = db.query(MaterialRequest).options(
        joinedload(MaterialRequest.items).joinedload(MaterialRequestItem.material)
    )

    if allowed_site_ids is not None:
        query = query.filter(MaterialRequest.site_id.in_(allowed_site_ids))
    if site_id is not None:
        verify_site_access(db, current_user, site_id)
        query = query.filter(MaterialRequest.site_id == site_id)
    if status_filter:
        query = query.filter(MaterialRequest.status == status_filter)

    return query.order_by(MaterialRequest.id.desc()).all()

@router.get(
    "/consolidated/summary",
    response_model=list[ConsolidatedMaterialDemand],
    dependencies=[Depends(require_roles("super_admin", "management", "procurement_manager"))],
)
def get_consolidated_demand(db: Session = Depends(get_db)):
    """Aggregates open/approved material requests across all sites for centralized procurement."""
    rows = (
        db.query(
            Material.id.label("material_id"),
            Material.material_code,
            Material.name.label("material_name"),
            Material.unit,
            func.sum(MaterialRequestItem.requested_qty).label("total_requested_qty"),
            func.coalesce(func.sum(MaterialRequestItem.approved_qty), Decimal("0.000")).label("total_approved_qty"),
            func.count(func.distinct(MaterialRequest.id)).label("request_count"),
        )
        .join(MaterialRequestItem, Material.id == MaterialRequestItem.material_id)
        .join(MaterialRequest, MaterialRequest.id == MaterialRequestItem.request_id)
        .filter(MaterialRequest.status.in_(["submitted", "partially_approved", "approved"]))
        .group_by(Material.id, Material.material_code, Material.name, Material.unit)
        .all()
    )
    return [
        ConsolidatedMaterialDemand(
            material_id=r.material_id,
            material_code=r.material_code,
            material_name=r.material_name,
            unit=r.unit,
            total_requested_qty=r.total_requested_qty,
            total_approved_qty=r.total_approved_qty,
            request_count=r.request_count,
        )
        for r in rows
    ]

@router.post(
    "/{request_id}/review",
    response_model=MaterialRequestOut,
    dependencies=[Depends(require_roles("super_admin", "management", "procurement_manager", "project_manager"))],
)
def review_material_request(
    request_id: int,
    payload: MaterialRequestReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = (
        db.query(MaterialRequest)
        .options(joinedload(MaterialRequest.items).joinedload(MaterialRequestItem.material))
        .filter(MaterialRequest.id == request_id)
        .first()
    )
    if not req:
        raise HTTPException(status_code=404, detail="Material request not found")

    if req.status in ("rejected", "fulfilled"):
        raise HTTPException(status_code=400, detail=f"Cannot review a request in '{req.status}' status")

    items_by_id = {item.id: item for item in req.items}

    if payload.decision == "rejected":
        for item in req.items:
            item.approved_qty = Decimal("0.000")
            item.item_status = "rejected"
        req.status = "rejected"

    elif payload.decision == "clarification_needed":
        req.status = "clarification_needed"

    else:
        # Handle full or partial approval while preserving original requested_qty
        decision_map = {d.item_id: d for d in payload.item_decisions}
        any_partial = False

        for item in req.items:
            if item.id in decision_map:
                dec = decision_map[item.id]
                if dec.approved_qty > item.requested_qty:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Approved quantity ({dec.approved_qty}) cannot exceed requested ({item.requested_qty})",
                    )
                item.approved_qty = dec.approved_qty
                if dec.remarks:
                    item.remarks = dec.remarks
            elif payload.decision == "approved":
                item.approved_qty = item.requested_qty

            if item.approved_qty is None or item.approved_qty == Decimal("0.000"):
                item.item_status = "rejected"
                any_partial = True
            elif item.approved_qty < item.requested_qty:
                item.item_status = "partially_approved"
                any_partial = True
            else:
                item.item_status = "approved"

        req.status = "partially_approved" if any_partial else "approved"

    db.add(
        ApprovalLog(
            entity_type="material_request",
            entity_id=req.id,
            action=payload.decision,
            acted_by=current_user.id,
            comments=payload.comments,
        )
    )

    db.commit()
    return (
        db.query(MaterialRequest)
        .options(joinedload(MaterialRequest.items).joinedload(MaterialRequestItem.material))
        .filter(MaterialRequest.id == req.id)
        .first()
    )
