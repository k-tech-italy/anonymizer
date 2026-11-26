# Changelog

## [Unreleased]

## [0.4.0] — 2026-11-26

- Added explicit named-field instructions that mask free-text values while keeping labels visible.
- Added a fictional PDF to test employee IDs and named free-text fields.

## [0.3.0] — 2026-11-26

- Added optional per-document detection instructions for Ollama.
- Restricted Ollama proposals to the selected model-assisted categories and added regression tests for the new request field.

## [0.2.0] — 2026-11-26

- Added per-document category selection, separate given-name and surname controls, and user-defined regex rules.
- Added regression tests for category selection, custom regex validation, and exact recovery.
- Translated the README and project documentation into English.
- Added the PolyForm Noncommercial License 1.0.0 and commercial licensing contact.

## [0.1.0] — 2026-11-26

- First local Anonymizer release for PDF, DOCX, and XLSX.
- Added Italian and English OCR for PDFs, rule-based and spaCy detection, and an optional Ollama profile.
- Added a preview, custom terms, file export, and byte-for-byte recovery of the original using an encrypted JSON file and password.
- Preserved field labels, filtered overly broad Ollama suggestions, and kept the password in the form when reprocessing a document.
- Added a fictional PDF sample for testing detection, preview, and recovery.
