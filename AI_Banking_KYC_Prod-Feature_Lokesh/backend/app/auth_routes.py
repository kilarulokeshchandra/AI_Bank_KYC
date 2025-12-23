from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .database import get_db, Base, engine
from .models import User
from .auth import get_password_hash, authenticate_user, create_access_token, get_current_user_from_token
from pydantic import BaseModel, EmailStr, validator
from typing import Optional
from datetime import date
import re
import logging
logger = logging.getLogger(__name__)


Base.metadata.create_all(bind=engine)

router = APIRouter(prefix='/auth')

class UserCreate(BaseModel):
    email: Optional[EmailStr] = None
    username: str
    password: str
    gender: Optional[str] = None
    dob: Optional[date] = None
    phone: Optional[str] = None
    is_admin: Optional[bool] = False

    @validator('username')
    def username_len(cls, v):
        if not (3 <= len(v) <= 50):
            raise ValueError('Username must be 3-50 characters')
        return v

    @validator('password')
    def password_len(cls, v):
        if not (6 <= len(v) <= 172):
            raise ValueError('Password must be 6-172 characters')
        if len(v.encode('utf-8')) > 172:
            raise ValueError('Password too long (max 172 bytes, in UTF-8)')
        return v

    @validator('dob')
    def dob_not_future(cls, v):
        if v and v > date.today():
            raise ValueError('DOB cannot be in the future')
        return v

    @validator('phone')
    def phone_valid(cls, v):
        if v:
            if not re.match(r'^\+?\d{7,15}$', v):
                raise ValueError('Phone must be 7-15 digits, optional leading +')
        return v

class UserLogin(BaseModel):
    username: str
    password: str



@router.post('/register')
def register(user: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == user.username).first():
        raise HTTPException(status_code=400, detail='Username exists')
    if user.email and db.query(User).filter(User.email == user.email).first():
        raise HTTPException(status_code=400, detail='Email exists')

    # Ensure password bytes length check (redundant because validator already enforces it,
    # but keep this catch to return a friendly error if hashing fails)
    pw = user.password
    logger.info("Register attempt username=%s char_len=%d byte_len=%d",
                user.username, len(pw), len(pw.encode('utf-8')))
    if len(pw.encode('utf-8')) > 172:
        raise HTTPException(status_code=400, detail='Password too long (max 72 bytes)')
    try:
        password_hash = get_password_hash(pw)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # allow setting the first registered user as admin (bootstrap)
    make_admin = False
    try:
        existing = db.query(User).count()
        if existing == 0 and user.is_admin:
            make_admin = True
    except Exception:
        make_admin = False

    new_user = User(
        username=user.username,
        password_hash=password_hash,
        email=user.email,
        gender=user.gender,
        dob=user.dob,
        phone=user.phone,
        is_admin=make_admin
    )
    db.add(new_user)
    db.commit()
    return {'message': 'User created', 'is_admin': make_admin}

@router.post('/token')
def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = authenticate_user(db, user.username, user.password)
    if not db_user:
        raise HTTPException(401, 'Invalid credentials')
    token = create_access_token({'sub': db_user.username, 'is_admin': bool(db_user.is_admin)})
    return {'access_token': token, 'token_type': 'bearer', 'is_admin': bool(db_user.is_admin)}

@router.get('/me')
def me(current_user: User = Depends(get_current_user_from_token)):
    return {
        'id': current_user.id,
        'username': current_user.username,
        'email': current_user.email,
        'gender': current_user.gender,
        'dob': current_user.dob.isoformat() if current_user.dob else None,
        'phone': current_user.phone,
        'is_admin': bool(current_user.is_admin)
    }
