from fastapi import APIRouter, UploadFile, Depends, HTTPException
from sqlalchemy.orm import Session
from .database import get_db
from .models import KYCRecord, AuditLog, User
from .auth import get_password_hash
from .kyc_doc_verification import run_doc_kyc
import shutil
import re
import json
import os
from pathlib import Path
from uuid import uuid4
import mimetypes
from fastapi.responses import FileResponse

router = APIRouter(prefix='/kyc')

def get_current_user(db: Session = Depends(get_db)):
    """
    Development helper: bypass authentication by returning an existing user
    or creating a default `devuser`. This lets you skip tokens during testing.
    """
    user = db.query(User).first()
    if user:
        return user
    # create a default dev user (password hash left empty)
    dev = User(username='devuser', password_hash='')
    db.add(dev)
    db.commit()
    db.refresh(dev)
    return dev

# Prefer token-based auth for production endpoints
from .auth import get_current_user_from_token

@router.post('/upload')
async def upload_document(id_proof: UploadFile | None = None,
    address_proof: UploadFile | None = None,
    photo: UploadFile | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)):

    fields = [('id_proof', id_proof), ('address_proof', address_proof), ('photo', photo)]
    saved = []

    # Simple parsing heuristics to extract fields from OCR text
    def parse_ocr_text(text):
        # Ensure text is always a string for parsing
        if isinstance(text, dict):
            text = text.get('error', '')
        if not isinstance(text, str):
            text = str(text)

        ocr_ok = True
        errors = []
        if not text or text.strip() == '' or text.lower().startswith('ocr failed'):
            ocr_ok = False
            errors.append(text if text else 'No text extracted')

        lowered = text.lower() if text else ''
        # Document type detection
        doc_type = 'Unknown'
        if 'aadhaar' in lowered or 'aadhar' in lowered:
            doc_type = 'Aadhaar Card'
        elif 'passport' in lowered:
            doc_type = 'Passport'
        elif 'voter' in lowered or 'elector' in lowered:
            doc_type = 'Voter ID'
        elif 'driving' in lowered:
            doc_type = 'Driving Licence'

        lines = [ln.strip() for ln in (text or '').splitlines() if ln.strip()]

        name = ''
        for i, ln in enumerate(lines):
            if 'name' in ln.lower():
                parts = ln.split(':')
                if len(parts) > 1 and parts[1].strip():
                    name = parts[1].strip()
                    break
                elif i + 1 < len(lines):
                    name = lines[i + 1].strip()
                    break
        if not name:
            # fallback: choose the longest line with letters
            candidates = [ln for ln in lines if any(c.isalpha() for c in ln) and len(ln.split()) >= 2]
            if candidates:
                name = max(candidates, key=lambda s: len(s))

        # Date of birth detection
        dob = ''
        m = re.search(r'(\d{2}[/-]\d{2}[/-]\d{4})', text or '')
        if m:
            dob = m.group(1)
        else:
            m = re.search(r'(\d{2}\s+[A-Za-z]{3,}\s+\d{4})', text or '')
            if m:
                dob = m.group(1)

        # Aadhaar-specific parsing heuristics
        if doc_type == 'Aadhaar Card':
            # Document number: try enrollment format first, then 12-digit Aadhaar
            m = re.search(r'\d{4}/\d{5}/\d{5}', text or '')
            if m:
                doc_number = m.group(0)
            else:
                m = re.search(r'\b(\d{4}\s*\d{4}\s*\d{4})\b', text or '')
                if m:
                    doc_number = re.sub(r'\s+', '', m.group(1))
                else:
                    m = re.search(r'\b(\d{12})\b', text or '')
                    if m:
                        doc_number = m.group(1)

            # Name: look for 'Name' label or uppercase name lines
            name = ''
            for i, ln in enumerate(lines):
                if re.search(r'\bname\b', ln, re.I):
                    parts = re.split(r':|\t', ln)
                    if len(parts) > 1 and parts[1].strip():
                        name = parts[1].strip()
                        break
                    elif i + 1 < len(lines):
                        name = lines[i + 1].strip()
                        break
            if not name:
                # prefer long uppercase lines that are not headers
                for ln in lines:
                    if ln.isupper() and len(ln.split()) >= 2 and 'AADHAAR' not in ln.upper() and 'UNIQUE' not in ln.upper():
                        name = ln.strip()
                        break

            # DOB: check common Aadhaar labels
            if not dob:
                m = re.search(r'DOB[:\s]*([0-3]?\d[/-][01]?\d[/-]\d{4})', text or '', re.I)
                if m:
                    dob = m.group(1)
                else:
                    m = re.search(r'DOB[:\s]*([0-9]{2}\s+[A-Za-z]{3,}\s+[0-9]{4})', text or '', re.I)
                    if m:
                        dob = m.group(1)

            # Address: Aadhaar often labels 'Address' and spans multiple lines
            address = ''
            for i, ln in enumerate(lines):
                if 'address' in ln.lower():
                    parts = ln.split(':')
                    if len(parts) > 1 and parts[1].strip():
                        address = parts[1].strip()
                    else:
                        addr_lines = []
                        for j in range(i + 1, min(i + 6, len(lines))):
                            # stop at gender, dob, or uid keywords
                            if any(k in lines[j].lower() for k in ['gender', 'dob', 'year', 'uid', 'aadhaar', 'name']):
                                break
                            addr_lines.append(lines[j])
                        address = ', '.join(addr_lines)
                    break
            if not address:
                # fallback: concatenate lines that look like address (contain digits or common words)
                cand = [ln for ln in lines if re.search(r'\b\d{6}\b', ln) or any(w in ln.lower() for w in ['street','road','city','village','district','state','pin','pincode'])]
                if cand:
                    address = ' '.join(cand[:3])

        # Document number detection (Aadhaar-like or 12-digit fallback)
        doc_number = ''
        m = re.search(r'\d{4}/\d{5}/\d{5}', text or '')
        if m:
            doc_number = m.group(0)
        else:
            m = re.search(r'\b\d{12}\b', text or '')
            if m:
                doc_number = m.group(0)
            else:
                # generic alphanumeric token as fallback
                m = re.search(r'\b([A-Z0-9]{6,20})\b', text or '')
                if m:
                    doc_number = m.group(0)

        # Address extraction: look for 'address' keyword or common address tokens
        address = ''
        for i, ln in enumerate(lines):
            if 'address' in ln.lower():
                parts = ln.split(':')
                if len(parts) > 1 and parts[1].strip():
                    address = parts[1].strip()
                else:
                    addr_lines = []
                    for j in range(i + 1, min(i + 4, len(lines))):
                        addr_lines.append(lines[j])
                    address = ', '.join(addr_lines)
                break
        if not address:
            addr_candidates = [ln for ln in lines if any(w in ln.lower() for w in ['street', 'st', 'road', 'rd', 'city', 'pincode', 'pin', 'district', 'state', 'village', 'near', 'house', 'addr', 'building']) or re.search(r'\b\d{6}\b', ln)]
            if addr_candidates:
                address = ' '.join(addr_candidates[:3])

        upload_status = 'Success'
        ocr_status = 'Success' if ocr_ok else 'Failed'
        errors_warnings = '; '.join(errors) if errors else ''

        return {
            'document_type': doc_type,
            'name': name,
            'date_of_birth': dob,
            'document_number': doc_number,
            'address': address,
            'upload_status': upload_status,
            'ocr_status': ocr_status,
            'errors_warnings': errors_warnings,
        }

    # process each uploaded file securely and store on disk
    UPLOAD_DIR = Path(os.environ.get('UPLOAD_DIR', 'uploads'))
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    ALLOWED_MIMES = {'application/pdf', 'image/jpeg', 'image/png'}
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB per file

    def sanitize_filename(name: str) -> str:
        # simple sanitization: keep alphanum, dash, underscore and dot
        return re.sub(r'[^A-Za-z0-9._-]', '_', name)

    for field, file in fields:
        if file is None:
            continue
        # validate mime type where possible
        content_type = (file.content_type or '').lower()
        if content_type not in ALLOWED_MIMES:
            # allow unknown image types if they have acceptable extensions
            ext = (file.filename or '').split('.')[-1].lower()
            if ext not in ('pdf', 'jpg', 'jpeg', 'png'):
                saved.append({'field': field, 'filename': file.filename if file else None, 'status': 'Failed', 'error': 'Unsupported file type'})
                continue

        # stream to file and enforce size limit
        user_dir = UPLOAD_DIR / str(current_user.id)
        user_dir.mkdir(parents=True, exist_ok=True)
        safe_name = sanitize_filename(file.filename or 'uploaded.bin')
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
                        saved.append({'field': field, 'filename': file.filename, 'status': 'Failed', 'error': 'File too large'})
                        break
                else:
                    pass
            if size > MAX_FILE_SIZE:
                continue
        except Exception as e:
            saved.append({'field': field, 'filename': file.filename, 'status': 'Failed', 'error': str(e)})
            continue

        # run KYC document verification
        print("Running KYC document verification...", target_path)
        text = run_doc_kyc(str(target_path))
        if field == 'photo':
            parsed = {}
            status = 'Success'
        else:
            parsed = {}
            status = 'Failed'

        # If run_doc_kyc returns a dict with data, treat as success
        status = text.get('kyc_passed')
        if status:
            parsed = text
            status = 'Success'
        else:
            status = 'Failed'

        
        # persist record with storage metadata
        rec = KYCRecord(user_id=current_user.id, filename=file.filename, file_path=str(target_path), content_type=content_type or mimetypes.guess_type(str(target_path))[0], file_size=size, status=status, extracted=json.dumps(text), doc_type=text.get('document_type', 'Unknown'))
        db.add(rec)
        db.commit()
        # create audit entry linked to this KYC record
        audit = AuditLog(action=f"Uploaded {file.filename}", user_id=current_user.id, kyc_id=rec.id)
        db.add(audit)
        db.commit()
        saved.append({'field': field, 'filename': file.filename, 'status': status, 'extracted': text, 'path': str(target_path), 'size': size})

    response = {'message': 'Documents processed', 'saved': saved}
    # If any document failed KYC, add remarks as reasons for user when kyc_passed is false
    failed_reasons = []
    for s in saved:
        extracted = s.get('extracted')
        if isinstance(extracted, dict) and extracted.get('kyc_passed') is False and extracted.get('reasons'):
            failed_reasons.extend(extracted['reasons'])
    if failed_reasons:
        response['reasons'] = failed_reasons
    return response


@router.get('/me')
def my_kyc_records(db: Session = Depends(get_db), current_user: User = Depends(get_current_user_from_token)):
    """Return last 3 KYC records for the authenticated user (no JSON extracted field)"""
    recs = db.query(KYCRecord).filter(KYCRecord.user_id == current_user.id).order_by(KYCRecord.created_at.desc()).limit(3).all()
    out = []
    for r in recs:
        out.append({
            'id': r.id,
            'filename': r.filename,
            'status': r.status,
            'created_at': r.created_at.isoformat(),
            'file_size': r.file_size,
            'content_type': r.content_type,
            'doc_type': r.doc_type
        })
    return out


@router.get('/{kyc_id}')
def get_kyc_detail(kyc_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user_from_token)):
    """Return a single KYC record if owner or admin"""
    rec = db.query(KYCRecord).filter(KYCRecord.id == kyc_id).first()
    if not rec:
        raise HTTPException(404, 'KYC record not found')
    # allow owner or admin
    if rec.user_id != current_user.id and not getattr(current_user, 'is_admin', False):
        raise HTTPException(403, 'Not authorized to view this record')
    extracted = None
    try:
        if rec.extracted:
            extracted = json.loads(rec.extracted)
    except Exception:
        extracted = rec.extracted
    return {'id': rec.id, 'filename': rec.filename, 'status': rec.status, 'created_at': rec.created_at.isoformat(), 'extracted': extracted, 'file_size': rec.file_size, 'content_type': rec.content_type, 'doc_type': rec.doc_type}


@router.get('/{kyc_id}/file')
def download_kyc_file(kyc_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user_from_token)):
    rec = db.query(KYCRecord).filter(KYCRecord.id == kyc_id).first()
    if not rec:
        raise HTTPException(404, 'KYC record not found')
    if rec.user_id != current_user.id and not getattr(current_user, 'is_admin', False):
        raise HTTPException(403, 'Not authorized to download this file')
    if not rec.file_path or not Path(rec.file_path).exists():
        raise HTTPException(404, 'File not found')
    return FileResponse(rec.file_path, media_type=rec.content_type or 'application/octet-stream', filename=rec.filename)

@router.get('/{kyc_id}/audit')
def kyc_audit(kyc_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user_from_token)):
    """Return audit log entries for a KYC record if owner or admin, including actor and kyc metadata"""
    rec = db.query(KYCRecord).filter(KYCRecord.id == kyc_id).first()
    if not rec:
        raise HTTPException(404, 'KYC record not found')
    if rec.user_id != current_user.id and not getattr(current_user, 'is_admin', False):
        raise HTTPException(403, 'Not authorized to view audit for this record')
    audits = db.query(AuditLog).filter(AuditLog.kyc_id == kyc_id).order_by(AuditLog.timestamp.desc()).all()
    out = []
    for a in audits:
        actor = db.query(User).filter(User.id == a.user_id).first()
        actor_name = actor.username if actor else None
        k = db.query(KYCRecord).filter(KYCRecord.id == a.kyc_id).first()
        kmeta = None
        if k:
            kmeta = {'id': k.id, 'filename': k.filename, 'file_size': k.file_size, 'content_type': k.content_type, 'doc_type': k.doc_type, 'created_at': k.created_at.isoformat()}
        out.append({'id': a.id, 'action': a.action, 'timestamp': a.timestamp.isoformat(), 'actor_id': a.user_id, 'actor_username': actor_name, 'kyc': kmeta})
    return out
