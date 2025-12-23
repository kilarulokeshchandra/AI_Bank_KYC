from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from .database import get_db
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
import os
from sqlalchemy.orm import Session
from .models import User
import logging

logger = logging.getLogger(__name__)
SECRET_KEY = os.environ.get('SECRET_KEY') or 'supersecretkey'
ALGORITHM = 'HS256'
ACCESS_TOKEN_EXPIRE_MINUTES = 60

try:
    import bcrypt as _bcrypt
    bcrypt_ok = hasattr(_bcrypt, "__about__")
except Exception:
    bcrypt_ok = False
    logger.warning("bcrypt module not available or incompatible")
    
if bcrypt_ok:
    try:
        pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')
    except Exception as e:
        logger.warning("bcrypt CryptContext init failed, falling back: %s", e)
        pwd_context = CryptContext(schemes=['sha256_crypt'], deprecated='auto')
else:
    logger.warning("bcrypt missing or incompatible, falling back to sha256_crypt")
    pwd_context = CryptContext(schemes=['sha256_crypt'], deprecated='auto')

try:
    pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')
except Exception as e:
    logger.warning("bcrypt CryptContext failed to initialize - falling back to sha256_crypt: %s", e)
    pwd_context = CryptContext(schemes=['sha256_crypt'], deprecated='auto')
# pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')
oauth2_scheme = OAuth2PasswordBearer(tokenUrl='auth/token')

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def authenticate_user(db: Session, username: str, password: str):
    user = db.query(User).filter(User.username == username).first()
    if not user or not verify_password(password, user.password_hash):
        return False
    return user

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({'exp': expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def get_current_user_from_token(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Could not validate credentials')
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get('sub')
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise credentials_exception
    return user


def admin_required(user: User = Depends(get_current_user_from_token)):
    if not getattr(user, 'is_admin', False):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Admin privileges required')
    return user
