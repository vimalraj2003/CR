"""User and role management endpoints."""

from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.middleware.auth import get_current_user, require_permissions
from app.models.user import User, Role, Department
from app.schemas.user import (
    UserOut, UserMe, UserCreate, UserUpdate,
    RoleCreate, RoleOut, DepartmentCreate, DepartmentOut,
)

router = APIRouter()


# ---- Current User ----

@router.get("/me", response_model=UserMe)
async def get_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User)
        .where(User.id == current_user.id)
        .options(selectinload(User.role), selectinload(User.department))
    )
    return result.scalar_one()


# ---- User CRUD (Admin) ----

@router.get("", response_model=list[UserOut])
async def list_users(
    is_active: bool = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:users")),
):
    query = select(User).options(
        selectinload(User.role), selectinload(User.department)
    )
    if is_active is not None:
        query = query.where(User.is_active == is_active)
    result = await db.execute(query.order_by(User.display_name))
    return result.scalars().all()


@router.post("", response_model=UserOut, status_code=201)
async def create_user(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:users")),
):
    user = User(
        email=data.email,
        display_name=data.display_name,
        role_id=data.role_id,
        department_id=data.department_id,
        is_active=True,
    )
    if data.password:
        from app.core.security import hash_password
        user.hashed_password = hash_password(data.password)
    db.add(user)
    await db.commit()
    result = await db.execute(
        select(User).where(User.id == user.id)
        .options(selectinload(User.role), selectinload(User.department))
    )
    return result.scalar_one()


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(
    user_id: UUID,
    data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:users")),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(user, field, value)
    await db.commit()
    result = await db.execute(
        select(User).where(User.id == user.id)
        .options(selectinload(User.role), selectinload(User.department))
    )
    return result.scalar_one()


# ---- Roles ----

@router.get("/roles", response_model=list[RoleOut])
async def list_roles(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Role).order_by(Role.name))
    return result.scalars().all()


@router.post("/roles", response_model=RoleOut, status_code=201)
async def create_role(
    data: RoleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:roles")),
):
    role = Role(name=data.name, permissions=data.permissions)
    db.add(role)
    await db.commit()
    return role


# ---- Departments ----

@router.get("/departments", response_model=list[DepartmentOut])
async def list_departments(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Department).order_by(Department.name))
    return result.scalars().all()


@router.post("/departments", response_model=DepartmentOut, status_code=201)
async def create_department(
    data: DepartmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permissions("admin:departments")),
):
    dept = Department(
        name=data.name,
        code=data.code,
        parent_id=data.parent_id,
        manager_id=data.manager_id,
    )
    db.add(dept)
    await db.commit()
    return dept
