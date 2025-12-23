from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .kyc import router as kyc_router
from .auth_routes import router as auth_router
from .admin_routes import router as admin_router

app = FastAPI(title='AI Banking KYC System')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(auth_router)
app.include_router(kyc_router)
app.include_router(admin_router)

# Ensure new columns exist (simple runtime migration for dev environments)
from .database import engine

try:
    with engine.connect() as conn:
        conn.execute("ALTER TABLE kyc_records ADD COLUMN IF NOT EXISTS extracted TEXT;")
    # Add kyc_id to audit_logs if missing
    try:
        conn.execute("ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS kyc_id INTEGER;")
    except Exception as e:
        print('Schema migration (add kyc_id to audit_logs) skipped or failed:', e)
except Exception as e:
    print('Schema migration (add extracted) skipped or failed:', e)

@app.get('/')
def health():
    return {'status': 'Backend running'}
