from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session
from .database import get_db
from .models import User, KYCRecord, AuditLog
from .auth import admin_required, get_current_user_from_token
from .kyc_doc_verification import  run_doc_kyc
from pydantic import BaseModel
import shutil
import json
import os
from pathlib import Path
from uuid import uuid4
import mimetypes
import re
from sqlalchemy import func

router = APIRouter(prefix='/admin')

class StatusUpdate(BaseModel):
    status: str

@router.get('/users')
def list_users(db: Session = Depends(get_db), _admin: User = Depends(admin_required)):
    users = db.query(User).all()
    return [{'id': u.id, 'username': u.username, 'email': u.email, 'gender': u.gender, 'dob': str(u.dob) if u.dob else None, 'phone': u.phone, 'is_admin': bool(u.is_admin)} for u in users]

@router.get('/users/{user_id}/kyc')
def get_user_kyc(user_id: int, db: Session = Depends(get_db), _admin: User = Depends(admin_required)):
    recs = db.query(KYCRecord).filter(KYCRecord.user_id == user_id).order_by(KYCRecord.created_at.desc()).all()
    out = []
    for r in recs:
        extracted = None
        try:
            if r.extracted:
                extracted = json.loads(r.extracted)
        except Exception:
            extracted = r.extracted
        out.append({'id': r.id, 'filename': r.filename, 'status': r.status, 'created_at': r.created_at.isoformat(), 'extracted': extracted, 'file_size': r.file_size, 'content_type': r.content_type, 'doc_type': r.doc_type})
    return out
@router.get('/users/{user_id}/audit')
def admin_user_audit(user_id: int, db: Session = Depends(get_db), _: User = Depends(admin_required)):
    # Return audits either performed by the user or targeting the user's KYC records
    audits = db.query(AuditLog).outerjoin(KYCRecord, AuditLog.kyc_id == KYCRecord.id).filter((AuditLog.user_id == user_id) | (KYCRecord.user_id == user_id)).order_by(AuditLog.timestamp.desc()).all()
    out = []
    for a in audits:
        actor = db.query(User).filter(User.id == a.user_id).first()
        actor_name = actor.username if actor else None
        k = None
        if a.kyc_id:
            krec = db.query(KYCRecord).filter(KYCRecord.id == a.kyc_id).first()
            if krec:
                k = {'id': krec.id, 'filename': krec.filename, 'doc_type': krec.doc_type, 'file_size': krec.file_size}
        out.append({'id': a.id, 'action': a.action, 'kyc_id': a.kyc_id, 'timestamp': a.timestamp.isoformat(), 'actor_id': a.user_id, 'actor_username': actor_name, 'kyc': k})
    return out
@router.post('/users/{user_id}/kyc/upload')
async def admin_upload(user_id: int, file: UploadFile, db: Session = Depends(get_db), _admin: User = Depends(admin_required)):
    UPLOAD_DIR = Path(os.environ.get('UPLOAD_DIR', 'uploads'))
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    ALLOWED_MIMES = {'application/pdf', 'image/jpeg', 'image/png'}
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

    content_type = (file.content_type or '').lower()
    if content_type not in ALLOWED_MIMES:
        ext = (file.filename or '').split('.')[-1].lower()
        if ext not in ('pdf', 'jpg', 'jpeg', 'png'):
            raise HTTPException(400, 'Unsupported file type')

    user_dir = UPLOAD_DIR / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r'[^A-Za-z0-9._-]', '_', file.filename or 'uploaded.bin')
    unique_name = f"{uuid4().hex}_{safe_name}"
    target_path = user_dir / unique_name
    size = 0
    try:
        with open(target_path, 'wb') as out:
            while True:
                chunk = file.file.read(8192)
                if not chunk:
                    break
                out.write(chunk)
                size += len(chunk)
                if size > MAX_FILE_SIZE:
                    out.close()
                    target_path.unlink(missing_ok=True)
                    raise HTTPException(400, 'File too large')
    except Exception as e:
        raise HTTPException(500, f'Failed to save file: {e}')

    text = run_doc_kyc(str(target_path))
    # If run_doc_kyc returns a dict, use it directly
    if isinstance(text, dict):
        preview = json.dumps(text)[:500]
        extracted = text
        status = 'Success' if text.get('kyc_passed') == True else 'Failed'
    else:
        preview = str(text)[:500]
        extracted = {'preview': preview, 'kyc_passed': 'Success'}
        status = 'Success' if text.get('kyc_passed') == True else 'Failed'
    record = KYCRecord(user_id=user_id, filename=file.filename, file_path=str(target_path), content_type=content_type or mimetypes.guess_type(str(target_path))[0], file_size=size, status=status, extracted=json.dumps(extracted))
    db.add(record)
    db.commit()
    # include admin username in audit action and use target user's username instead of id when available
    target_user = db.query(User).filter(User.id == user_id).first()
    target_name = target_user.username if target_user else str(user_id)
    audit = AuditLog(action=f"Admin {_admin.username} uploaded {file.filename} for user {target_name}", user_id=_admin.id, kyc_id=record.id)
    db.add(audit)
    db.commit()
    return {'message': 'Uploaded', 'filename': file.filename, 'status': status, 'preview': preview}

@router.patch('/kyc/{kyc_id}')
def update_kyc_status(kyc_id: int, s: StatusUpdate, db: Session = Depends(get_db), _admin: User = Depends(admin_required)):
    rec = db.query(KYCRecord).filter(KYCRecord.id == kyc_id).first()
    if not rec:
        raise HTTPException(404, 'KYC not found')
    if s.status not in ['Pending', 'Success', 'Failed', 'Approved', 'Rejected']:
        raise HTTPException(400, 'Invalid status')
    rec.status = s.status
    db.commit()
    # include target user's username in audit message when possible
    target_user = db.query(User).filter(User.id == rec.user_id).first()
    target_name = target_user.username if target_user else str(rec.user_id)
    audit = AuditLog(action=f"Admin {_admin.username} set status {s.status} for kyc {kyc_id} (user {target_name})", user_id=_admin.id, kyc_id=kyc_id)
    db.add(audit)
    db.commit()
    return {'message': 'Updated', 'status': s.status}

@router.get('/admin/metrics')
def admin_metrics(db: Session = Depends(get_db), _admin: User = Depends(get_current_user_from_token)):
    total_uploads = db.query(func.count(KYCRecord.id)).scalar() or 0
    pending = db.query(func.count(KYCRecord.id)).filter(KYCRecord.status == 'Pending').scalar() or 0
    approved = db.query(func.count(KYCRecord.id)).filter(KYCRecord.status == 'Approved').scalar() or 0
    rejected = db.query(func.count(KYCRecord.id)).filter(KYCRecord.status == 'Rejected').scalar() or 0
    failed = db.query(func.count(KYCRecord.id)).filter(KYCRecord.status == 'Failed').scalar() or 0
    last_upload = db.query(KYCRecord).order_by(KYCRecord.created_at.desc()).first()
    last_approval = db.query(KYCRecord).filter(KYCRecord.status == 'Approved').order_by(KYCRecord.created_at.desc()).first()
    return {
        'total_uploads': total_uploads,
        'pending': pending,
        'approved': approved,
        'rejected': rejected,
        'failed': failed,
        'last_upload': last_upload.created_at.isoformat() if last_upload else None,
        'last_approval': last_approval.created_at.isoformat() if last_approval else None
    }
