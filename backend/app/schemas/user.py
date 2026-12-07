"""Pydantic schemas for users, roles, and departments."""

from datetime import datetime
from uuid import UUID
from typing import Optional
from pydantic import BaseModel, EmailStr


# --- Roles ---
class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None
    permissions: list[str] = []

class RoleCreate(RoleBase):
    pass

class RoleOut(RoleBase):
    id: UUID
    model_config = {"from_attributes": True}


# --- Departments ---
class DepartmentBase(BaseModel):
    name: str
    code: str
    parent_id: Optional[UUID] = None
    manager_id: Optional[UUID] = None

class DepartmentCreate(DepartmentBase):
    pass

class DepartmentOut(DepartmentBase):
    id: UUID
    model_config = {"from_attributes": True}


# --- Users ---
class UserBase(BaseModel):
    email: EmailStr
    display_name: str

class UserCreate(UserBase):
    password: Optional[str] = None
    role_id: UUID
    department_id: Optional[UUID] = None

class UserUpdate(BaseModel):
    display_name: Optional[str] = None
    role_id: Optional[UUID] = None
    department_id: Optional[UUID] = None
    is_active: Optional[bool] = None
    proxy_user_id: Optional[UUID] = None
    proxy_until: Optional[str] = None

class UserOut(UserBase):
    id: UUID
    is_active: bool
    role_id: UUID
    department_id: Optional[UUID] = None
    avatar_url: Optional[str] = None
    created_at: datetime
    role: Optional[RoleOut] = None
    model_config = {"from_attributes": True}

class UserMe(UserOut):
    permissions: list[str] = []


# --- Auth ---
class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

class SSOCallbackData(BaseModel):
    code: str
    state: Optional[str] = None
