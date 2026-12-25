from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.permissions import (
    get_accessible_site_ids,
    get_current_user,
    require_roles,
    verify_site_access,
)
from app.database.connection import get_db
from app.models.project import Project, Site, UserSiteAssignment
from app.models.user import User
from app.schemas.project import (
    SiteAssignRequest,
    SiteAssignmentOut,
    SiteCreate,
    SiteOut,
)

router = APIRouter(prefix="/api/v1/sites", tags=["Construction Sites"])

@router.post(
    "",
    response_model=SiteOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "management", "project_manager"))],
)
def create_site(payload: SiteCreate, db: Session = Depends(get_db)):
    if not db.query(Project).filter(Project.id == payload.project_id).first():
        raise HTTPException(status_code=404, detail="Parent project not found")
    if db.query(Site).filter(Site.site_code == payload.site_code).first():
        raise HTTPException(status_code=400, detail="Site code already exists")

    site = Site(**payload.model_dump())
    db.add(site)
    db.commit()
    db.refresh(site)
    return site

@router.get("", response_model=list[SiteOut])
def list_my_sites(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    allowed_ids = get_accessible_site_ids(db, current_user)
    query = db.query(Site)
    if allowed_ids is not None:
        query = query.filter(Site.id.in_(allowed_ids))
    return query.order_by(Site.id.desc()).all()

@router.get("/{site_id}", response_model=SiteOut)
def get_site(
    site_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return verify_site_access(db, current_user, site_id)

@router.post(
    "/{site_id}/assign",
    response_model=SiteAssignmentOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "management", "project_manager"))],
)
def assign_user_to_site(
    site_id: int,
    payload: SiteAssignRequest,
    db: Session = Depends(get_db),
):
    if not db.query(Site).filter(Site.id == site_id).first():
        raise HTTPException(status_code=404, detail="Site not found")
    if not db.query(User).filter(User.id == payload.user_id).first():
        raise HTTPException(status_code=404, detail="User not found")

    existing = (
        db.query(UserSiteAssignment)
        .filter(
            UserSiteAssignment.site_id == site_id,
            UserSiteAssignment.user_id == payload.user_id,
        )
        .first()
    )
    if existing:
        return existing

    assignment = UserSiteAssignment(site_id=site_id, user_id=payload.user_id)
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment
