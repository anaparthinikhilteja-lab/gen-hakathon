from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.auth.rbac import ROLE_PERMISSIONS, create_access_token, get_current_user
from app.db.database import get_db
from app.db.models import User
from app.schemas.domain import LoginRequest, LoginResponse, UserProfile

router = APIRouter(prefix="/api/auth", tags=["Authentication & RBAC"])


@router.get("/roles")
def list_demo_roles(db: Session = Depends(get_db)) -> list[dict]:
    users = db.query(User).all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "full_name": u.full_name,
            "role": u.role,
            "email": u.email,
            "assigned_entity_id": u.assigned_entity_id,
            "permissions": ROLE_PERMISSIONS.get(u.role, []),
        }
        for u in users
    ]


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    query = db.query(User)
    if payload.username:
        user = query.filter(User.username == payload.username).first()
    elif payload.role:
        user = query.filter(User.role == payload.role).first()
    else:
        user = query.filter(User.role == "emergency_admin").first()

    if not user:
        raise HTTPException(status_code=404, detail="Matching user account not found")

    token = create_access_token(user)
    profile = UserProfile(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        role=user.role,  # type: ignore[arg-type]
        email=user.email,
        assigned_entity_id=user.assigned_entity_id,
    )
    return LoginResponse(
        access_token=token,
        user=profile,
        permissions=ROLE_PERMISSIONS.get(user.role, []),
    )


@router.get("/me", response_model=UserProfile)
def get_me(current_user: UserProfile = Depends(get_current_user)) -> UserProfile:
    return current_user
