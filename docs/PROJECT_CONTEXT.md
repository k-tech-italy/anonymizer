# Project context

Anonymizer is an Italian-language app for sharing pseudonymized copies of PDFs, DOCX documents, and XLSX workbooks while retaining a local recovery path. Identifiers can remain in the output. The preview and custom terms let users review and refine detection.

## Components and workflow

| File | Responsibility |
| --- | --- |
| `app.py` | Flask routes, upload and local-origin validation, preview, responses, and downloads. |
| `documents.py` | Extracts PDFs with PyMuPDF and Tesseract, reads Word and Excel files, and builds fresh exports. |
| `detector.py` | Recognized fields, detection rules, Italian spaCy model, user-supplied terms and regex rules, and optional Ollama suggestions. |
| `recovery.py` | Encrypts the original and verifies that the recovery file matches the export. |
| `templates/index.html`, `static/` | Interface, preview, form handling, and downloads. |
| `Dockerfile`, `compose.yaml` | Waitress runtime, loopback binding, Ollama profile, and model download. |

`POST /api/anonymize` accepts a multipart upload with the document, password, custom terms, regex rules, and options. With `category_selection=1` it uses the submitted `categories` values. Omitting all categories in that mode enables custom-only processing, while omitting the flag uses all built-in categories. It extracts segments, replaces values, builds an export, and returns JSON with the preview, replacement count, and both files encoded in Base64. `POST /api/restore` accepts the export, recovery JSON, and password and returns the original as a download. Both POST requests require an `Origin` header matching the local origin.

## Decisions and constraints

- The app encrypts a complete copy of the original, so recovery also restores content and layout omitted from the export. The current format is `anon-recovery-v1`, which uses AES-256-GCM with a key derived using scrypt. The export's SHA-256 hash is part of the authenticated data, so users must keep the exact exported file.
- PDF and DOCX exports rebuild the text in a simplified layout. XLSX exports preserve cell coordinates and available values and assign generic worksheet names. Building fresh files avoids carrying over the source images, comments, metadata, and attachments.
- Tesseract reads Italian and English and operates on PDFs. The main limits are 12 MB for the source file, 100 PDF pages, 400,000 extracted characters, and 24,000 extracted characters with Ollama enabled.
- Category selection applies to built-in field rules, patterns, spaCy, and Ollama. Custom terms and regex rules run independently. Name-part selection uses explicit labels when available and otherwise estimates the split in free text. A regex group named `value` lets the rule select only part of the match.
- Recognized labels such as `Nome:` remain visible. Ollama supplements the rules and spaCy with suggestions that can be verified in the text and pass the detector's filters.
- When Ollama is enabled, the optional `llm_instructions` field supplies up to 1,000 characters of detection guidance. The request keeps the guidance separate from the document text and restricts the model schema to selected Ollama categories. The server still checks results against the source and detector filters. With **Altri identificativi (Ollama)** selected, an explicit instruction such as `Anonimizza il campo "Stato"` also applies a local rule to matching colon-delimited lines, regardless of the model’s proposals. Built-in categories retain their own selection controls.
- The pseudonymization form keeps the password in the field while the user reprocesses a document. The app does not write it to browser storage or a database.
