"""Authentication endpoints: login, SSO callback, token refresh."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.config import settings
from app.core.security import (
    create_access_token, create_refresh_token, decode_token,
    verify_password, hash_password,
)
from app.models.user import User, Role
from app.schemas.user import TokenResponse, LoginRequest, RefreshRequest, UserOut

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Email + password login (fallback when SSO is not configured)."""
    result = await db.execute(
        select(User).where(User.email == body.email, User.is_active == True, User.deleted_at == None)
    )
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    # Load role for permissions
    role_result = await db.execute(select(Role).where(Role.id == user.role_id))
    role = role_result.scalar_one_or_none()

    token_data = {
        "sub": str(user.id),
        "email": user.email,
        "role": role.name if role else "requester",
        "permissions": role.permissions if role else [],
    }
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token({"sub": str(user.id)})

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Exchange a refresh token for a new access + refresh pair."""
    payload = decode_token(body.refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    user_id = payload.get("sub")
    result = await db.execute(
        select(User).where(User.id == user_id, User.is_active == True)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    role_result = await db.execute(select(Role).where(Role.id == user.role_id))
    role = role_result.scalar_one_or_none()

    token_data = {
        "sub": str(user.id),
        "email": user.email,
        "role": role.name if role else "requester",
        "permissions": role.permissions if role else [],
    }
    new_access = create_access_token(token_data)
    new_refresh = create_refresh_token({"sub": str(user.id)})

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/sso/login")
async def sso_login():
    """Redirect the user to the IdP for SSO authentication."""
    if not settings.OIDC_DISCOVERY_URL:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="SSO not configured. Set OIDC_DISCOVERY_URL in environment.",
        )
    # In production, use authlib to build the OIDC authorization URL
    return {
        "redirect_url": f"{settings.OIDC_DISCOVERY_URL}/authorize"
        f"?client_id={settings.OIDC_CLIENT_ID}"
        f"&redirect_uri={settings.OIDC_REDIRECT_URI}"
        f"&response_type=code&scope=openid email profile groups",
        "message": "Redirect the browser to redirect_url",
    }


@router.get("/callback")
async def sso_callback(code: str, state: str = None, db: AsyncSession = Depends(get_db)):
    """Handle the IdP callback after SSO authentication.

    In production this exchanges the authorization code for tokens via authlib,
    extracts user claims, and creates/updates the local user record.
    """
    # Placeholder: in real implementation, exchange code with IdP
    # For now, return a message explaining the flow
    return {
        "message": "SSO callback received. In production, this exchanges the code "
        "for ID/access tokens, extracts claims (sub, email, groups), "
        "creates or updates the user, maps groups to roles, "
        "and returns JWT tokens.",
        "code": code,
    }


@router.post("/logout")
async def logout():
    """Logout (client-side: discard tokens; server-side: optional token blacklist)."""
    return {"message": "Logged out. Discard access and refresh tokens on the client."}
