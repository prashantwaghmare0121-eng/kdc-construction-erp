from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserCreate(BaseModel):
    employee_code: str = Field(..., min_length=3, max_length=30, examples=["KDC-EMP-002"])
    full_name: str = Field(..., min_length=2, max_length=120, examples=["Rohan Kulkarni"])
    email: EmailStr = Field(..., examples=["rohan.site@kdc-dummy.in"])
    phone: str | None = Field(default=None, max_length=20, examples=["+91-9876543210"])
    password: str = Field(..., min_length=8, max_length=72)
    role_name: str = Field(..., examples=["site_supervisor"])

class RoleOut(BaseModel):
    id: int
    name: str
    description: str | None = None

    model_config = {"from_attributes": True}

class UserOut(BaseModel):
    id: int
    employee_code: str
    full_name: str
    email: str
    phone: str | None
    is_active: bool
    created_at: datetime
    role: RoleOut

    model_config = {"from_attributes": True}
