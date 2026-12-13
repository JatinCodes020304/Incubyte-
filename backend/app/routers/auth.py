from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import JWT_ALGORITHM, JWT_SECRET
from app.models import User
from app.schemas import LoginRequest, TokenResponse, UserRegistration, UserResponse
from app.security import current_user


router = APIRouter(prefix="/api/auth", tags=["authentication"])
password_hash = PasswordHash.recommended()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegistration, db: Session = Depends(get_db)) -> User:
    user = User(
        email=payload.email,
        hashed_password=password_hash.hash(payload.password),
        role="USER",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email is already registered") from exc
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(User).filter(User.email == payload.email).one_or_none()
    if user is None or not password_hash.verify(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": user.id, "role": user.role, "iat": now, "exp": now + timedelta(minutes=30)},
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
def get_current_user(user: User = Depends(current_user)) -> User:
    return user
