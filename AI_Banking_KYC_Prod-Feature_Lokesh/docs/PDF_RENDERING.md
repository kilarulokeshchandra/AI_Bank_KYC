# PDF Rendering Options

This document describes local options to render `docs/END_USER_MANUAL-print.html` to PDF.

Local options (recommended for privacy):

1) Chrome / Edge headless (fast)
- Command (PowerShell example):
  "C:\Program Files\Google\Chrome\Application\chrome.exe" --headless --disable-gpu --print-to-pdf="docs/END_USER_MANUAL.pdf" "file:///C:/full/path/to/repo/docs/END_USER_MANUAL-print.html"
- Or run the helper script: `.\scripts\generate_pdf.ps1`

2) Puppeteer (Node.js) fallback
- Install dependencies: from repo root run:
  cd scripts
  npm install
- Then run:
  node render_pdf.js "docs/END_USER_MANUAL-print.html" "docs/END_USER_MANUAL.pdf"
- The script uses Puppeteer to launch Chromium and print the page as A4 PDF with margins.

3) wkhtmltopdf or pandoc
- Install wkhtmltopdf and run:
  wkhtmltopdf docs/END_USER_MANUAL-print.html docs/END_USER_MANUAL.pdf
- Or with pandoc (requires wkhtmltopdf or pdf-engine):
  pandoc docs/END_USER_MANUAL.md -s -o docs/END_USER_MANUAL.pdf --pdf-engine=wkhtmltopdf

Notes
- The local approaches keep your content private and do not send it to external services.
- Puppeteer downloads a Chromium binary when `npm install` runs; ensure sufficient disk space and network access for installation.
- If you run into permission issues on Windows, run PowerShell as Administrator when creating files in `docs/`.

