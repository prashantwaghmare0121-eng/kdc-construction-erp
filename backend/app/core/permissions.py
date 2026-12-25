from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session, joinedload

from app.core.security import decode_access_token
from app.database.connection import get_db
from app.models.project import Project, Site, UserSiteAssignment
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

COMPANY_WIDE_ROLES = {"super_admin", "management", "procurement_manager", "accounts"}

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None or "sub" not in payload:
        raise credentials_exception

    email: str = payload["sub"]
    user = (
        db.query(User)
        .options(joinedload(User.role))
        .filter(User.email == email)
        .first()
    )
    if user is None or not user.is_active:
        raise credentials_exception
    return user

def require_roles(*allowed_roles: str):
    """Restricts an endpoint to specific KDC roles."""
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role(s): {', '.join(allowed_roles)}",
            )
        return current_user

    return role_checker

def get_accessible_site_ids(db: Session, user: User) -> list[int] | None:
    """Returns None if user has company-wide access, or a list of permitted site_ids."""
    if user.role.name in COMPANY_WIDE_ROLES:
        return None

    assigned = (
        db.query(UserSiteAssignment.site_id)
        .filter(UserSiteAssignment.user_id == user.id)
        .all()
    )
    site_ids = {row[0] for row in assigned}

    if user.role.name == "project_manager":
        managed_sites = (
            db.query(Site.id)
            .join(Project, Site.project_id == Project.id)
            .filter(Project.project_manager_id == user.id)
            .all()
        )
        site_ids.update(row[0] for row in managed_sites)

    return list(site_ids)

def verify_site_access(db: Session, user: User, site_id: int) -> Site:
    """Ensures the site exists and the user is authorized to access it."""
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Site not found")

    allowed_ids = get_accessible_site_ids(db, user)
    if allowed_ids is not None and site_id not in allowed_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You are not assigned to this construction site",
        )
    return site
