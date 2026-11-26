# Anonymizer

A local web app for pseudonymizing PDFs, Word documents (`.docx`), and Excel workbooks (`.xlsx`). The container exposes the app on loopback only. The standard workflow works offline after the initial build.

## Getting started

With Docker and Docker Compose installed, run this command from the project directory:

```sh
docker compose up --build
```

Open [http://localhost:8080](http://localhost:8080). The initial build downloads the libraries, OCR language data, and Italian spaCy model. The app does not save uploaded documents or passwords to a database or volume. Run `docker compose down` to stop the service.

## Pseudonymization and recovery

1. Upload a PDF, DOCX, or XLSX file up to 12 MB and set a recovery password of at least 12 characters.
2. Check the preview. If any sensitive data remains, add terms or phrases one per line under **Termini aggiuntivi** and process the document again. Matching is case-insensitive and uses word boundaries.
3. Download the pseudonymized document and `recupero.json`. After reviewing the result, share only the pseudonymized document. Keep the JSON and the password separate.
4. Open **Ripristina**, upload the downloaded pseudonymized document and its recovery JSON, and enter the password. The app downloads the exact original bytes with a normalized filename.

The JSON contains a complete copy of the original encrypted with AES-256-GCM. The app derives the key from the password using scrypt and a random salt. It authenticates the pairing with the SHA-256 hash of the pseudonymized document. Any change to the exported copy prevents recovery, even if the text looks identical. The JSON can be larger than the original file. A strong password protects the JSON if someone obtains a copy.

## Choosing what to pseudonymize

Open **Cosa pseudonimizzare** before processing. All built-in categories start selected. Use **Deseleziona tutte** to clear them, then choose what to mask. For example, select **IBAN** alone or select **Nome** and **Cognome** independently. Custom terms and regex rules work with all built-in categories disabled.

Separate fields and recognized Excel headers distinguish given names from surnames. In free text, when only one part is selected, the app assumes the first word of a detected full name is the given name and the remaining words are the surname. Check compound names, reversed names, and one-word mentions in the preview.

Enter one pattern per line under **Regole personalizzate (regex)**. Use `\bPRAT-\d{6}\b` to mask references like `PRAT-123456`. To keep context in a larger match, put the value to mask in a group named `value`, for example `^Pratica interna: (?P<value>PRAT-\d{6})$`. Patterns run on each line of extracted text or cell content. The app accepts up to 12 patterns of up to 300 characters each and reports invalid or slow patterns.

## OCR and detection

The app combines the Italian spaCy model with rules for email addresses, Italian tax codes and IBANs, VAT numbers, Italian phone numbers, addresses, and numeric dates. In Excel, it also processes cells under recognized first-row headers such as **Nome**, **Cognome**, and **Data di nascita**. Detection depends on the extracted text and its context. Check the preview, especially for scans, clinical data, and unlabeled fields. Repeated values detected in the same category receive the same placeholder within a document.

Tesseract reads Italian and English. The app uses it for PDF pages with no extractable text, images, or unreadable characters. You can apply OCR to every PDF page in the detection options. The limits are 100 PDF pages and 400,000 characters of extracted text.

The app builds exports from the processed text and values:

- **PDF** — The app lays out the text in a new PDF and omits the source images and layout.
- **Word** — Paragraphs, table text, headers, and footers go into the body of a new DOCX. The export omits images, notes, comments, and formatting.
- **Excel** — The export preserves worksheet cell coordinates and available values and gives worksheets generic names. It omits formulas, formatting, charts, and comments. A formula result appears only if the original workbook contains its cached value.

OCR operates on PDFs. To process text embedded in Word or Excel images, first export the relevant pages as a PDF.

## Optional local language model

To enable Ollama for additional context-based detection, download the Qwen 2.5 1.5B model once, then start the dedicated profile:

```sh
docker compose run --rm model-download
docker compose --profile llm up --build
```

Enable **Integra il rilevamento con Ollama locale** in the form. The app checks suggestions against the source text and keeps its rules and spaCy enabled. This mode supports up to 24,000 extracted characters. Downloading the model requires internet access. During processing, Ollama runs on an internal Docker network with no ports published to the host. The `models` volume stores the model weights. Run `docker compose --profile llm down` to stop both services.

Once enabled, **Istruzioni per Ollama** accepts up to 1,000 characters of optional guidance for the current document. Describe terms, columns, or identifiers specific to your documents. For example, enter `I valori dopo «Matricola» sono identificativi dei dipendenti.` and select **Altri identificativi (Ollama)** to help detect employee IDs. Selected categories and the app's filters still determine which values can be replaced. Use a custom regex when the value has a known, fixed format.

To mask a named field containing free text, select **Altri identificativi (Ollama)** and enter `Anonimizza il campo "Stato"`. For a line such as `Stato: richiesta in lavorazione`, the app preserves the label and masks the value. This explicit field rule matches labels followed by a colon at the start of a line. Built-in fields such as **Nome** still follow their own category selections. Try both workflows with the [fictional employee PDF](esempi/scheda-matricola-fittizia.pdf).

## Versions and handoff

The current version is in [VERSION](VERSION) and appears in the app footer. See the [changelog](CHANGELOG.md) for changes by release.

- [Project context](docs/PROJECT_CONTEXT.md) covers the architecture, workflows, and design decisions.
- [Handoff](docs/HANDOFF.md) explains how to resume work and verify behavior.
- [Agent instructions](AGENTS.md) and the [release process](docs/RELEASING.md) cover repository work and versioning.

## License

Anonymizer is source-available under the [PolyForm Noncommercial License 1.0.0](LICENSE).

- **Noncommercial use** is permitted under the license. Examples include personal study, research, hobby projects, and use by eligible organizations such as charities, educational institutions, public research organizations, and government institutions.
- **Commercial use** requires a separate commercial license, including commercial use in a company's products, services, or internal systems. Contact K-Tech s.r.l. at [info@k-tech.it](mailto:info@k-tech.it).
