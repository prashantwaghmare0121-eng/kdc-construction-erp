from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.permissions import get_current_user, require_roles
from app.database.connection import get_db
from app.models.material import Material, MaterialCategory
from app.models.user import User
from app.schemas.material import (
    MaterialCategoryCreate,
    MaterialCategoryOut,
    MaterialCreate,
    MaterialOut,
)

router = APIRouter(prefix="/api/v1/materials", tags=["Material Catalog"])

@router.post(
    "/categories",
    response_model=MaterialCategoryOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "management", "procurement_manager"))],
)
def create_category(payload: MaterialCategoryCreate, db: Session = Depends(get_db)):
    if db.query(MaterialCategory).filter(MaterialCategory.name == payload.name).first():
        raise HTTPException(status_code=400, detail="Category already exists")
    cat = MaterialCategory(**payload.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat

@router.get("/categories", response_model=list[MaterialCategoryOut])
def list_categories(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(MaterialCategory).order_by(MaterialCategory.name).all()

@router.post(
    "",
    response_model=MaterialOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("super_admin", "management", "procurement_manager"))],
)
def create_material(payload: MaterialCreate, db: Session = Depends(get_db)):
    if db.query(Material).filter(Material.material_code == payload.material_code).first():
        raise HTTPException(status_code=400, detail="Material code already exists")
    if not db.query(MaterialCategory).filter(MaterialCategory.id == payload.category_id).first():
        raise HTTPException(status_code=404, detail="Material category not found")
    mat = Material(**payload.model_dump())
    db.add(mat)
    db.commit()
    db.refresh(mat)
    return mat

@router.get("", response_model=list[MaterialOut])
def list_materials(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(Material).filter(Material.is_active.is_(True)).order_by(Material.name).all()
