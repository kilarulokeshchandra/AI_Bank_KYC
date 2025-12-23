# End User Manual — AI Banking KYC 📘

Version: 0.1
Date: 2025-12-22

**Printable HTML:** `docs/END_USER_MANUAL-print.html` — open in a browser and use Print → Save as PDF to export a PDF.

---

## Overview ✨
This guide helps end users (customers) use the KYC web application to register, sign in, upload identity documents, check KYC status and download results. It describes screens, step-by-step workflows, help tips and troubleshooting actions.

**Organization:** TCS Bank Ltd.

> Note: This manual covers the end-user experience (non-admin). For admin tasks, see the Admin Guide (separate document).

---

## Quick Start 🚀
1. Open the app: http://localhost:3000 (or the deployed URL provided by your organization).
2. Register a new account (if you don't have one).
3. Sign in using your username and password.
4. Upload the required documents (ID proof, Address proof, Photo).
5. Monitor the upload status in **My Uploads**. If any file fails OCR, follow the guidance to re-upload.

---

## Screens & UI Elements (Description) 🖥️

### Header Bar (top) 🔧
- **Brand / Title**: App name on the left (`KYC Dashboard`).
- **Right**: shows **Signed in: <username>** when authenticated and a **Logout** button. When not authenticated, shows **Sign in** and **Register** buttons.

### Login / Register Screen
- **Sign in form**: `Username`, `Password`, `Login` button.
- **Register form**: Fields for `Username`, `Password`, `Email` (optional), `Phone`, `Gender`, `DOB`, and a `Register` button.
- Validation is enforced and helpful inline errors are shown.

### Dashboard / Main Screen
- When logged out, you see the `Sign in` / `Register` card.
- When logged in, you see the **Logged in as** summary widget, **Profile**, **Upload documents**, and **My Uploads**.
- **Toasts** (green/red banners) show brief success or error messages at the top.

### Upload Documents screen
- Fields to attach **ID Proof**, **Address Proof**, and **Photo**.
- Buttons:
  - **Upload documents** — sends files to the backend for OCR & validation.
  - **Refresh** in My Uploads view.
- Each file shows `Selected: <filename>` after selection.

### My Uploads screen
- Lists the user's uploaded records (filename, type, size, created date, status).
- Click **View** on a record to see extracted values, activity audit and download option (if file exists and authorized).

---

## End-User Workflows (Step-by-step) ✅

### 1) Register (Create Account)
1. Click **Register** on the header or the login card.
2. Fill `Username` (3-50 chars), `Password` (6-172 chars), and optional fields.
3. Click **Register**.
- Success: a confirmation toast appears and you can log in.
- Error: inline message (e.g., `Username exists` or `Password too short`).

### 2) Sign In
1. Enter `Username` and `Password` on the Sign in card.
2. Click **Login**.
- Success: you will see the dashboard with your name, profile summary, and upload cards.
- Error: `Login failed` (incorrect username/password) shown as a toast.

### 3) Upload Documents (KYC)
1. On the **Upload documents** card, attach all required files:
   - **ID Proof** (e.g., Passport, Aadhaar, Driving License)
   - **Address Proof** (utility bill, passport page with address, Aadhaar)
   - **Photo** (clear face photo)
2. Click **Upload documents**.
3. Wait for the response; the backend runs OCR and returns extracted fields or structured failures.
- Successful response shows `Documents processed` with extracted preview.
- If OCR fails for any file, server returns a 400 with `failures` describing which file failed and why. Re-upload the failing file after correcting.

**Allowed types**: `.pdf`, `.jpg`, `.jpeg`, `.png`
**Max size**: 10 MB per file

> Tip: Use clear, well-lit scans not rotated or blurred. For PDFs, both searchable and image PDFs are supported.

### 4) View results
1. Open **My Uploads** and find the record.
2. Click **View** to see extracted fields and activity timeline.
3. To download the original file (if available), use the **Download** link on the detail view.

---

## Error Messages & Help (Common issues) ⚠️

- **Unsupported file type**
  - Cause: File has disallowed mime or extension (.exe etc.)
  - Fix: Use a supported format (.jpg/.png/.pdf)

- **File too large**
  - Cause: File > 10 MB
  - Fix: Reduce file size (scan at lower DPI or crop), then re-upload.

- **OCR failed / Image appears blank or too blurry to read**
  - Cause: Image is unreadable or OCR engine could not extract text.
  - Fix: Retake the photo or provide a clearer scan; ensure document text is legible.

- **Login failed / Invalid credentials**
  - Cause: Wrong username or password
  - Fix: Re-enter credentials, ensure correct capitalization; use registration if you have no account.

- **Username exists**
  - Cause: Username is already taken during registration
  - Fix: Choose a different username or contact support to recover access.

- **Unauthorized / 401 / 403**
  - Cause: Missing or expired token, or insufficient privileges for admin-only endpoints.
  - Fix: Sign in again; contact support if you're supposed to have higher privileges.

If an issue persists, capture screenshots and file names and reach out to your support team with the details.

---

## Privacy & Security Notes 🔒
- Uploaded documents are stored under the configured `UPLOAD_DIR` on the server. Only authorized personnel (the account owner and admins) can view associated records.
- Passwords are stored as hashes only.
- Do not share your credentials. If you suspect account compromise, contact support and change your password.

---

## Accessibility & Tips ♿
- Forms have clear labels and large, touch-friendly buttons.
- Use tab/keyboard navigation: Tab moves between form inputs, Enter submits forms.
- If you need additional accessibility support (screen readers, larger fonts), contact the support team to discuss accommodations.

---

## FAQs ❓
Q: How long does OCR take?
A: Typical small images process in a few seconds; heavy PDFs or low-resource servers may take longer. If OCR fails repeatedly, follow the "OCR failed" steps above.

Q: Can I use my mobile phone to upload?
A: Yes — use a clear photo and attach it as the photo or document upload. Use the browser's file picker.

Q: Who can see my uploaded documents?
A: Your account and admins. Admins will only access files for verification, as per organizational policy.

---

## Support & Contact 📞
If you need help, provide:
- Your username
- A description of the problem
- Screenshots and file names (if relevant)

Contact: support@tcsbank.com

---

## Appendix — Screenshots / Assets 📸
Add screenshots here (recommended filenames):
- `screens/login.png` — Sign in screen
- `screens/register.png` — Register form
- `screens/dashboard.png` — Logged-in dashboard view
- `screens/upload.png` — Upload documents screen
- `screens/my_uploads.png` — My Uploads list
- `screens/kyc_detail.png` — KYC detail + audit modal

> How to capture: Use your OS screenshot tool (Win: Win+Shift+S) and save images in `docs/screens/` or attach to support tickets.

---

If you'd like, I can also generate a printable PDF version of this manual or add localized/translated copies — which would you prefer next? 
