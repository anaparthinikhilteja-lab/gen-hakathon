from datetime import datetime, timedelta, timezone
from typing import Callable, Iterable, Optional
import jwt
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session
from app.config import get_settings
from app.db.database import get_db
from app.db.models import User
from app.schemas.domain import UserProfile

ROLE_PERMISSIONS: dict[str, list[str]] = {
    "emergency_admin": [
        "dashboard:view", "map:view", "inventory:read", "inventory:write",
        "vehicles:read", "vehicles:write", "orders:read", "orders:create",
        "orders:assign", "agents:read", "agents:run", "approvals:decide",
        "scenarios:inject", "analytics:view", "alerts:ack",
    ],
    "logistics_manager": [
        "dashboard:view", "map:view", "inventory:read", "inventory:write",
        "vehicles:read", "vehicles:write", "orders:read", "orders:assign",
        "agents:read", "agents:run", "approvals:decide", "analytics:view",
    ],
    "supplier": [
        "dashboard:view", "map:view", "inventory:read", "inventory:write",
        "orders:read", "approvals:confirm_supply",
    ],
    "driver": [
        "dashboard:view", "map:view", "vehicles:read", "vehicles:update_delivery",
        "orders:read",
    ],
    "emergency_officer": [
        "dashboard:view", "map:view", "inventory:read", "vehicles:read",
        "orders:read", "orders:create", "agents:read", "agents:run",
        "scenarios:inject", "analytics:view", "alerts:ack",
    ],
}


def create_access_token(user: User) -> str:
    settings = get_settings()
    payload = {
        "sub": user.id,
        "username": user.username,
        "role": user.role,
        "full_name": user.full_name,
        "exp": datetime.now(timezone.utc) + timedelta(hours=24),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        ) from exc


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> UserProfile:
    """Resolve authenticated user from Bearer JWT or explicit role header (demo convenience)."""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        claims = decode_access_token(token)
        user = db.query(User).filter(User.id == claims.get("sub")).first()
        if user:
            return UserProfile(
                id=user.id,
                username=user.username,
                full_name=user.full_name,
                role=user.role,  # type: ignore[arg-type]
                email=user.email,
                assigned_entity_id=user.assigned_entity_id,
            )

    if x_user_role:
        user = db.query(User).filter(User.role == x_user_role).first()
        if user:
            return UserProfile(
                id=user.id,
                username=user.username,
                full_name=user.full_name,
                role=user.role,  # type: ignore[arg-type]
                email=user.email,
                assigned_entity_id=user.assigned_entity_id,
            )

    # Default read-friendly Emergency Admin demo user if unauthenticated in local command sandbox
    default_user = db.query(User).filter(User.role == "emergency_admin").first()
    if not default_user:
        raise HTTPException(status_code=401, detail="No active user found")
    return UserProfile(
        id=default_user.id,
        username=default_user.username,
        full_name=default_user.full_name,
        role=default_user.role,  # type: ignore[arg-type]
        email=default_user.email,
        assigned_entity_id=default_user.assigned_entity_id,
    )


def require_roles(allowed_roles: Iterable[str]) -> Callable[[UserProfile], UserProfile]:
    allowed = set(allowed_roles)

    def _checker(current_user: UserProfile = Depends(get_current_user)) -> UserProfile:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' lacks permission for this action. Allowed roles: {sorted(allowed)}",
            )
        return current_user

    return _checker
