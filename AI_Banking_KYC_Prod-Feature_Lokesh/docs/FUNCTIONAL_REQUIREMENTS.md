# Functional Requirements — AI Banking KYC

Version: 0.1
Date: 2025-12-22
Author: Generated

---

## 1. Purpose
This document describes the functional requirements for the AI Banking KYC system — a web application that allows users to register, authenticate, upload KYC documents, and view KYC status; and provides admin capabilities to manage users and review/approve/reject KYC.

## 2. Scope
In-scope:
- User registration, login (token), profile view
- Uploading KYC documents (ID, address proof, photo)
- OCR processing and extraction of KYC fields (name, doc type, doc number, DOB, address)
- Persistent storage of KYC records and extracted data
- Admin interfaces: list users, view user KYC, upload on behalf of user, set KYC status, view audit logs
- File storage on local filesystem (configurable via UPLOAD_DIR)

Out-of-scope (for this version):
- SSO / external identity providers
- Multi-tenancy
- Automatic classification with ML models beyond heuristics
- Background queue-based processing (optional recommendation documented separately)

## 3. Actors
- End user (registered customer)
- Anonymous user (visitor)
- Admin user (manage users and KYC)
- System (OCR service/module)

## 4. Functional Requirements (IDs and short descriptions)

FR-001: User Registration
- Description: Allow anonymous users to create an account (username, password, optional email, gender, phone, DOB). The first registered user may be created as admin if requested.
- Inputs: username, password, email (opt), phone (opt), gender (opt), dob (opt), is_admin (opt)
- Validation: username 3-50 chars; password 6-172 chars and <= 172 UTF-8 bytes; phone matches ^\+?\d{7,15}$; dob not in future.
- Acceptance criteria: POST /auth/register returns success; duplicate username/email rejected with 400; first user can be admin.

FR-002: User Authentication
- Description: Allow users to obtain access token by providing username & password.
- Inputs: username, password
- Acceptance criteria: POST /auth/token returns access token and is_admin flag on valid credentials; invalid credentials return 401.

FR-003: Profile
- Description: Return authenticated user's profile.
- Endpoint: GET /auth/me
- Acceptance criteria: returns id, username, email, phone, dob, gender, is_admin (boolean).

FR-004: File Upload (KYC)
- Description: Authenticated users can upload files: id_proof, address_proof, photo (multipart form). Each file validated for mime and size.
- Constraints: accepted types: image/* (jpg/png) and application/pdf; max file size 10 MB per file.
- Processing: store files under UPLOAD_DIR/<user_id>/, run OCR on each file, parse extracts, persist KYCRecord and audit entry for each success.
- Acceptance criteria: successful request returns 200 with saved details; if any file OCR fails, return 400 with structured failure details describing which file(s) failed and why.

FR-005: View my uploads
- Description: Authenticated users can list their uploaded KYC records.
- Endpoint: GET /kyc/me
- Acceptance criteria: returns KYC records for the user including metadata and parsed extracted data (if present).

FR-006: KYC record detail & download
- Description: Owner or admin can view KYC detail (GET /kyc/{id}) and download file (GET /kyc/{id}/file).
- Authorization: owner or admin only.
- Acceptance criteria: correct metadata returned; download returns the file with original filename and proper content-type or 404 if missing.

FR-007: Admin: list users and user KYC
- Description: Admins can list all users (GET /admin/users) and view specific user KYC (GET /admin/users/{id}/kyc) and audit entries (GET /admin/users/{id}/audit).
- Acceptance criteria: endpoints return full lists with relevant metadata, 403 for non-admins.

FR-008: Admin: upload for user
- Description: Admin can upload a KYC file on behalf of a user (POST /admin/users/{id}/kyc/upload) with same validation rules as FR-004.
- Acceptance criteria: returns uploaded status and preview; add audit entry mentioning admin user.

FR-009: Admin: update KYC status
- Description: Admin can change a KYC record's status (PATCH /admin/kyc/{id}) to one of [Pending, Success, Failed, Approved, Rejected]. Audit entry created.
- Acceptance criteria: status updated and audit logged; invalid status returns 400.

FR-010: Audit Trail
- Description: All user and admin actions that change state (uploads, status changes, admin uploads) create an AuditLog entry with timestamp and actor.
- Acceptance: queries for audit logs return chronological entries with actor metadata.

FR-011: Error Handling and Input Validation
- Description: All endpoints must validate inputs and return meaningful HTTP status codes and messages (400 for validation, 401/403 for auth/authorization, 404 for missing resources, 500 for server errors).

## 5. Non-Functional Requirements (NFRs)

NFR-001: Performance
- Upload response should return within a reasonable time for typical small files (<10 MB), but OCR may add latency. Target synchronous path to finish under 8-15 seconds for simple images. Consider background processing for heavy loads.

NFR-002: Reliability
- The system must persist uploaded files and DB records reliably. Handle partial failures (e.g., OCR fails) by returning structured errors and cleaning up partial files for failed items.

NFR-003: Security
- All auth-protected endpoints require Bearer token.
- Do not leak sensitive data (passwords, raw token). Backend must store only password hashes.
- Secrets must be stored in environment variables (SECRET_KEY, DATABASE_URL) and, in production, managed with secrets manager.

NFR-004: Scalability
- The backend is stateless and should be horizontally scalable. File storage must be moved to shared durable storage (S3) for multi-instance scaling.

NFR-005: Maintainability
- Code should include modular OCR component that can switch between engines (Paddle, Tesseract, ocrmypdf).

NFR-006: Observability
- Important actions (failed OCR, status changes, auth failures) should be logged; add health endpoints and metrics as next steps.

## 6. Acceptance Criteria / Test Cases (examples)

TC-01: Register a user (happy path)
- Steps: POST /auth/register with valid input
- Expected: 200 success, user created, login works.

TC-02: Duplicate username
- Steps: POST /auth/register with existing username
- Expected: 400 with message "Username exists".

TC-03: Login with wrong password
- Steps: POST /auth/token with incorrect password
- Expected: 401

TC-04: Upload valid KYC files
- Steps: POST /kyc/upload with id_proof, address_proof, photo and valid token
- Expected: 200 with saved entries, files present under UPLOAD_DIR/<user_id>/

TC-05: Upload with unsupported type
- Steps: POST /kyc/upload with .exe file or disallowed mime
- Expected: 400 with 'Unsupported file type'

TC-06: OCR failure
- Steps: POST /kyc/upload with an image that OCR can't read
- Expected: 400 with detailed failure object referencing the failing field and reason; other successful files preserved.

TC-07: Admin changes status
- Steps: PATCH /admin/kyc/{id} as admin to 'Approved'
- Expected: 200, status updated, audit record created.

TC-08: Authorization checks
- Steps: access admin endpoints as non-admin user
- Expected: 403

## 7. Mapping of FRs to API Endpoints
- FR-001 -> POST /auth/register
- FR-002 -> POST /auth/token
- FR-003 -> GET /auth/me
- FR-004 -> POST /kyc/upload
- FR-005 -> GET /kyc/me
- FR-006 -> GET /kyc/{id}, GET /kyc/{id}/file
- FR-007 -> GET /admin/users, GET /admin/users/{id}/kyc, GET /admin/users/{id}/audit
- FR-008 -> POST /admin/users/{id}/kyc/upload
- FR-009 -> PATCH /admin/kyc/{id}
- FR-010 -> All mutating endpoints create an AuditLog record

## 8. Data Validation Rules
- username: required, 3-50 characters
- password: required, 6-172 characters and <= 172 bytes UTF-8
- email: optional, must be a valid email format if present
- phone: optional, regex ^\+?\d{7,15}$
- DOB: if provided, date not in future
- Files: mime in [image/jpeg, image/png, application/pdf] or acceptable extension; size <= 10MB
- KYC status: limited to [Pending, Success, Failed, Approved, Rejected]

## 9. Error codes and messages (summary)
- 400: Invalid input, validation errors, OCR failures with a structured 'failures' array
- 401: Invalid credentials or missing/invalid token
- 403: Access denied to resource (admin-only operations)
- 404: Resource not found (KYC record, file)
- 500: Internal server error — should be logged and not leak internals to client

## 10. Constraints and Assumptions
- The first user may be created as admin at registration time (bootstrap behavior).
- Local file storage is acceptable in dev, but production should use S3 or other durable storage.
- OCR engines may be optional or swapped at runtime; fallback to pytesseract if paddleocr not available.

## 11. Future / Optional Requirements
- FR-101: Asynchronous Upload Processing — queue files and process OCR in background; return 202 Accepted.
- FR-102: Replace local storage with S3 and add signed URLs for file downloads.
- FR-103: Add email verification and password reset flows.
- FR-104: Add role management and more granular permissions.

## 12. Glossary
- OCR: Optical Character Recognition
- KYC: Know Your Customer
- UPLOAD_DIR: configured filesystem path where files are stored

---

Document created and saved to `docs/FUNCTIONAL_REQUIREMENTS.md`. Please review and indicate any additions or clarifications to include.