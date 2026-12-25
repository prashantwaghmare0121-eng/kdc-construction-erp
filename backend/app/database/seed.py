from sqlalchemy.orm import Session
from app.database.connection import SessionLocal
from app.models.user import Role, User
from app.core.security import hash_password

DEFAULT_ROLES = [
    ("super_admin", "Complete system access, user management, and configuration"),
    ("management", "Company-wide analytics, approvals, and project oversight"),
    ("procurement_manager", "Material requests, supplier comparison, and purchase orders"),
    ("project_manager", "Assigned projects, budgets, and supervisor oversight"),
    ("site_supervisor", "Site material requests, DPR, attendance, and deliveries"),
    ("inventory_manager", "Stock receipts, transfers, and inventory audits"),
    ("accounts", "Expense verification, vendor payments, and financial reports"),
]


def seed_initial_data(db: Session) -> None:
    for role_name, desc in DEFAULT_ROLES:
        existing = db.query(Role).filter(Role.name == role_name).first()
        if not existing:
            db.add(Role(name=role_name, description=desc))
    db.commit()

    # Create initial dummy Super Admin if not present
    admin_email = "admin@kdc-dummy.in"
    if not db.query(User).filter(User.email == admin_email).first():
        super_admin_role = db.query(Role).filter(Role.name == "super_admin").first()
        admin_user = User(
            employee_code="KDC-ADMIN-001",
            full_name="KDC System Admin (Dummy)",
            email=admin_email,
            phone="+91-9000000001",
            hashed_password=hash_password("Admin@1234"),
            role_id=super_admin_role.id,
            is_active=True,
        )
        db.add(admin_user)
        db.commit()


if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed_initial_data(db)
        print("Seeded 7 KDC roles and initial Super Admin (admin@kdc-dummy.in / Admin@1234).")
    finally:
        db.close()
