from datetime import date, datetime, timezone
from decimal import Decimal
from sqlalchemy import (
    String,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.base import Base

class MaterialCategory(Base):
    __tablename__ = "material_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    materials: Mapped[list["Material"]] = relationship("Material", back_populates="category")

class Material(Base):
    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    material_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("material_categories.id", ondelete="RESTRICT"), nullable=False
    )
    unit: Mapped[str] = mapped_column(String(20), nullable=False)  # bags, kg, tonnes, cft, cum, pieces, litres, units
    specifications: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    category: Mapped["MaterialCategory"] = relationship("MaterialCategory", back_populates="materials")

class MaterialRequest(Base):
    __tablename__ = "material_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    request_number: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    site_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("sites.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    requested_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    required_by_date: Mapped[date] = mapped_column(Date, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False, default="medium")  # low, medium, high, urgent
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="submitted", index=True
    )  # submitted, partially_approved, approved, rejected, clarification_needed, fulfilled
    purpose_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    site = relationship("Site")
    requester = relationship("User", foreign_keys=[requested_by])
    items: Mapped[list["MaterialRequestItem"]] = relationship(
        "MaterialRequestItem", back_populates="request", cascade="all, delete-orphan"
    )

class MaterialRequestItem(Base):
    __tablename__ = "material_request_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    request_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("material_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    material_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("materials.id", ondelete="RESTRICT"), nullable=False
    )
    requested_qty: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    approved_qty: Mapped[Decimal | None] = mapped_column(Numeric(12, 3), nullable=True)
    item_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="pending"
    )  # pending, approved, partially_approved, rejected
    remarks: Mapped[str | None] = mapped_column(String(255), nullable=True)

    request: Mapped["MaterialRequest"] = relationship("MaterialRequest", back_populates="items")
    material: Mapped["Material"] = relationship("Material")

class ApprovalLog(Base):
    __tablename__ = "approval_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)  # material_request, purchase_order, etc.
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(40), nullable=False)  # approved, partially_approved, rejected, clarification_requested
    acted_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    comments: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    actor = relationship("User")
