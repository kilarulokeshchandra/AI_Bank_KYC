from sqlalchemy import Column, Integer, String, Date, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from .database import Base
from datetime import datetime

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)

    # new fields
    email = Column(String, unique=True, index=True, nullable=True)
    gender = Column(String, nullable=True)
    dob = Column(Date, nullable=True)
    phone = Column(String, nullable=True)
    # admin flag
    is_admin = Column(Boolean, default=False)

class KYCRecord(Base):
    __tablename__ = 'kyc_records'
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    filename = Column(String)
    # new file storage fields
    file_path = Column(String, nullable=True)
    content_type = Column(String, nullable=True)
    file_size = Column(Integer, nullable=True)
    doc_type = Column(String, default='Unknown')
    status = Column(String, default='Pending')
    extracted = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    user = relationship('User')

class AuditLog(Base):
    __tablename__ = 'audit_logs'
    id = Column(Integer, primary_key=True, index=True)
    action = Column(String)
    user_id = Column(Integer, ForeignKey('users.id'))
    # link to a specific KYC record when applicable
    kyc_id = Column(Integer, ForeignKey('kyc_records.id'), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
