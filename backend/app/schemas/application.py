"""Pydantic schemas for the application registry (application master)."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


def _clean_code(v: str) -> str:
    v = v.strip().upper()
    if not v.replace("_", "").replace("-", "").isalnum():
        raise ValueError("Code may only contain letters, numbers, '-' and '_'")
    return v


class ApplicationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    code: str = Field(min_length=1, max_length=50)
    description: Optional[str] = None
    owner_id: UUID

    _code = field_validator("code")(_clean_code)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name is required")
        return v


class ApplicationUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    code: Optional[str] = Field(default=None, min_length=1, max_length=50)
    description: Optional[str] = None
    owner_id: Optional[UUID] = None
    is_active: Optional[bool] = None

    @field_validator("code")
    @classmethod
    def _code(cls, v: Optional[str]) -> Optional[str]:
        return _clean_code(v) if v is not None else v


class ApplicationOut(BaseModel):
    id: UUID
    name: str
    code: str
    description: Optional[str] = None
    owner_id: UUID
    owner_name: Optional[str] = None
    is_active: bool
    cr_count: int = 0
    created_at: datetime
    updated_at: datetime
