# AI Banking KYC - Architecture

## Overview
This repository implements a lightweight KYC (Know Your Customer) system composed of three main services:

- Frontend: React single-page app (SPA) used by end users and admins to register, login, upload documents, and view status.
- Backend: FastAPI application exposing REST endpoints for authentication, KYC uploads, admin operations, and audit logs.
- AI agent / OCR: OCR processing module (in-process code + optional helper service) used to extract text from uploaded images/PDFs.

Persistence is handled by a PostgreSQL database. File uploads are stored on local disk under a configured `UPLOAD_DIR` (default `uploads/`). The app is orchestrated using Docker Compose (see `docker-compose.yml`).

## Component Summary

- frontend (service: `frontend`)
  - Tech: React (create-react-app / react-scripts)
  - Port: 3000
  - Responsibilities: Login / Register, Upload UI (ID, address, photo), view user uploads and profile, admin UI for managing users and KYC status.

- backend (service: `backend`)
  - Tech: Python, FastAPI
  - Port: 8000
  - Responsibilities: User management (register/login/token/me), KYC upload processing, audit logs, admin endpoints for listing users and updating KYC status, file download.
  - Key modules: `app/main.py`, `app/auth_routes.py`, `app/kyc.py`, `app/admin_routes.py`, `app/ai_ocr.py` (OCR helpers), `app/models.py` (data models)

- ai_agent (service: `ai_agent`)
  - Tech: Streamlit + pytesseract (optional interactive OCR helper)
  - Port: 8501
  - Responsibilities: Optional manual/inspection UI to run OCR locally.

- database (service: `postgres`)
  - Tech: Postgres 15
  - Port: 5432
  - Responsibilities: Stores `users`, `kyc_records`, and `audit_logs` tables.

## Data Model

- User
  - id, username, password_hash, email, phone, dob, gender, is_admin

- KYCRecord
  - id, user_id -> users.id, filename, file_path, content_type, file_size, doc_type, status, extracted (JSON text), created_at

- AuditLog
  - id, action, user_id, kyc_id (nullable), timestamp

## Key API Endpoints

- Auth
  - POST /auth/register — register new users (first user can be created as admin)
  - POST /auth/token — login, returns access token (JWT-like opaque token)
  - GET /auth/me — returns profile for current token

- KYC
  - POST /kyc/upload — multipart upload of up to three fields (id_proof, address_proof, photo). Requires auth.
  - GET /kyc/me — returns authenticated user's KYC records
  - GET /kyc/{id} — detail (owner or admin)
  - GET /kyc/{id}/file — download file (owner or admin)
  - GET /kyc/{id}/audit — audit entries for record (owner or admin)

- Admin
  - GET /admin/users — list users (admin only)
  - GET /admin/users/{id}/kyc — list user's KYC (admin only)
  - GET /admin/users/{id}/audit — user audit entries
  - POST /admin/users/{id}/kyc/upload — admin upload on behalf of user
  - PATCH /admin/kyc/{id} — update KYC status (admin only)

## File Storage & Uploads

- Default upload directory: `uploads/`.
- Files are stored under `uploads/<user_id>/<uuid>_<sanitized_filename>`.
- Accepts: PDFs and images (jpg, jpeg, png). Max file size: 10 MB (config in code).
- `UPLOAD_DIR` env var can override the location.

## OCR Processing

- Backend contains `app/ai_ocr.py` which:
  - Uses `paddleocr` if available (preferred), otherwise `pytesseract`.
  - For PDFs: prefers `ocrmypdf` + `pdfminer`, otherwise rasterizes pages and runs image OCR.
  - Returns extracted text or a string beginning with `OCR failed:` on errors.
- The KYC upload path (`POST /kyc/upload`) calls `extract_text()` and then parses results via heuristics to extract name, document number, doc type, DOB and address.

## Authentication & Authorization

- Token-based authentication is implemented in `app/auth.py` using a simple bearer token approach (opaque JWT-like token returned by `/auth/token`).
- Protected endpoints depend on token to fetch `current_user`. There is also an `admin_required` dependency for admin-only endpoints.

## Docker & Deployment

- `docker-compose.yml` defines 4 services: `postgres`, `backend`, `frontend`, `ai_agent`.
- Environment used for backend:
  - `DATABASE_URL` (postgres connection string) — configured in `docker-compose.yml`
  - `SECRET_KEY` — currently `supersecretkey` in the compose file (change in production)
  - `UPLOAD_DIR` (optional)
- Run locally:
  - docker-compose up --build
  - Frontend: http://localhost:3000
  - Backend: http://localhost:8000
  - Streamlit agent (optional): http://localhost:8501

## Sequence: Upload Flow (high level)

1. User selects files in frontend and POSTs multipart to `/kyc/upload` with Authorization: Bearer <token>
2. Backend receives files and validates type/size. Files saved to `UPLOAD_DIR/<user_id>/`.
3. Backend calls `extract_text(path)` for each file. If OCR fails for a file, the backend signals the client with a structured error describing which files failed (HTTP 400 with details).
4. For successful OCR results: parsing heuristics extract fields, a `KYCRecord` is created, `AuditLog` entry is created, DB commit.
5. Backend returns structured JSON describing saved files/extracted preview.

## Diagrams

- **Application flow diagram (recommended)**: `docs/diagrams/architecture-flow.mmd` (Mermaid flowchart). Render using the Mermaid CLI or online editor. Example render command:

```bash
# render to PNG/SVG (requires @mermaid-js/mermaid-cli)
# install: npm i -g @mermaid-js/mermaid-cli
mmdc -i docs/diagrams/architecture-flow.mmd -o docs/diagrams/architecture-flow.png
```

Application flow (mermaid):

```mermaid
flowchart LR
  subgraph Users
    Browser[User Browser / SPA]
    AdminUser[Admin Console]
  end

  Browser -->|HTTPS| Frontend[React SPA (3000)]
  AdminUser -->|HTTPS| Frontend

  Frontend -->|REST: /auth, /kyc, /admin| Backend[FastAPI (8000)]

  Backend -->|SQL read/write| Postgres[(Postgres 5432)]
  Backend -->|Store files| FileSystem[[uploads/ (local) or S3]]
  Backend -->|Sync OCR call| OCRModule[OCR module / ai_agent]
  OCRModule -->|Uses| OCR_Engine[(Paddle / Tesseract / ocrmypdf)]

  Backend -->|HTTP responses| Frontend

  subgraph Optional_Background_Worker
    Backend -->|enqueue job| Queue[(Redis / RabbitMQ)]
    Queue --> Worker[OCR Worker(s)]
    Worker -->|writes| FileSystem
    Worker -->|writes| Postgres
    Worker -->|notifies| Backend
  end

  %% Notes
  classDef notes fill:#f8f9fb,stroke:#e6eef7;
  Note1["Notes:\n- For production, move uploads to durable object store (S3).\n- Prefer async OCR (queue + workers) for scalability."]:::notes
  FileSystem --> Note1
```

Component diagram (mermaid):

```mermaid
graph TD
  Browser[User Browser / SPA]
  Browser -->|HTTPS| Frontend[React Frontend (3000)]
  Frontend -->|HTTP REST| Backend[FastAPI Backend (8000)]
  Backend -->|SQL| Postgres[(Postgres DB 5432)]
  Backend -->|File I/O| FileSystem[[Uploads Directory]]
  Backend -->|OCR call| AI[OCR module / ai_agent (optional)]
  AI -->|pytesseract / Paddle / ocrmypdf| Engine[OCR engine]
```

Sequence diagram (upload):

```mermaid
sequenceDiagram
  participant U as User
  participant F as Frontend
  participant B as Backend
  participant DB as Postgres
  participant FS as FileSystem
  U->>F: Select files & submit
  F->>B: POST /kyc/upload (multipart + Bearer token)
  B->>FS: Save uploaded files
  B->>B: extract_text(file)
  alt OCR success
    B->>DB: Insert KYCRecord, AuditLog
    DB-->>B: OK
    B-->>F: 200 {saved: [...]}
  else OCR failed
    B-->>F: 400 {failures: [...]}
  end
  F-->>U: Show results
```

## Observability & Logging

- Backend prints migration messages and uses exception handling to return helpful errors.
- Additions recommended:
  - Structured logs (JSON) + central logging (e.g., ELK or Loki)
  - Basic health endpoints and metrics (Prometheus)
  - Sentry or similar for error tracking

## Security Considerations

- The `SECRET_KEY` in `docker-compose.yml` must be rotated and injected via a secrets manager or environment in production.
- Use HTTPS / TLS in front of the services (reverse proxy like Nginx, Traefik) in production.
- File uploads stored on disk: consider virus scanning and a dedicated object store (S3) for durability.
- Rate-limit upload endpoints and add size checks (already present in code).
- Consider stronger password policy, email confirmation, and two-factor auth for admins.

## Scaling & High-Availability

- Stateless backend: scale backend replicas behind a load balancer. Ensure `UPLOAD_DIR` is moved to shared storage (S3, NFS) or use a separate object storage service.
- The Postgres DB should be run as a managed service or with replication/failover.
- OCR: CPU intensive — consider running OCR workers in a separate worker pool (Kubernetes Jobs or a queue + workers) and make `POST /kyc/upload` asynchronous (return accepted, process in background), or autoscale OCR workers.

## Testing & Development

- Use the provided docker-compose for local development: it wires Postgres, backend, frontend, and optionally the ai_agent.
- Default DB credentials are in docker-compose (change for CI/production).
- To run tests, add unit tests around `ai_ocr.extract_text` (mock files), endpoint tests (pytest + testclient), and integration tests using a test Postgres instance.

---

## Useful Commands

- Start locally: docker-compose up --build
- Rebuild backend only: docker-compose build backend && docker-compose up -d backend
- Run DB migrations / schema adjustments: the backend does simple runtime `ALTER TABLE` attempts during startup.

---

## Recommendations / Next Steps

- Move file storage to S3 or other durable object storage.
- Add background worker pattern for OCR to make uploads faster and more robust.
- Introduce TLS/HTTPS via a reverse proxy and manage secrets securely.
- Add monitoring, structured logging and alerting.


---

Document created based on repository contents as of commit in working tree; review and expand with deployment diagrams or architecture decision records (ADR) as needed.
