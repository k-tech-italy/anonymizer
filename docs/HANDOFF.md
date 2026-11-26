# Handoff

To continue with another AI, open the `anonymizer` repository, describe the requested change, and point it to these files:

1. `AGENTS.md` for repository instructions.
2. `docs/PROJECT_CONTEXT.md` for architecture and design decisions.
3. `docs/HANDOFF.md` for setup, verification, and test coverage.
4. `VERSION`, `CHANGELOG.md`, and the output of `git log --oneline -8` for the current project state.

## Setup and checks

From the repository root, run these commands:

```sh
docker compose config --quiet
node --check static/app.js
docker compose up --build
```

Open `http://localhost:8080`. See the [README](../README.md) for the Ollama setup commands.

Use `esempi/scheda-cliente-fittizia.pdf` for the manual check:

1. Process the PDF. Verify that the title, introductory sentence, and labels such as `Nome:` stay readable and that both occurrences of the same email address use the same placeholder.
2. Add `PROGETTO GIRASOLE` under **Termini aggiuntivi** and click **Elabora documento** again. The app should replace the term and keep the password field filled in.
3. Download both files and restore the original. Compare the original and restored PDFs with `cmp original.pdf restored.pdf`, substituting the actual paths. A wrong password or a different exported file should produce an error.
4. Under **Cosa pseudonimizzare**, clear all categories, select only **IBAN**, and process the PDF. Confirm the IBAN is masked and that names and email addresses remain visible. Then clear categories and custom terms, enter `^Pratica interna: (?P<value>PROGETTO GIRASOLE)$` under **Regole personalizzate (regex)**, and verify that only the practice value is masked.
5. If you change extraction or export, repeat the workflow with a scanned PDF, a DOCX with a header and a table, and an XLSX with sensitive column headers and numeric values.

## Ollama instructions check

With the `llm` profile running, upload the [fictional employee PDF](../esempi/scheda-matricola-fittizia.pdf), which contains `Matricola: MAT-123456` and `Stato: richiesta in lavorazione`. Clear the default categories, select **Altri identificativi (Ollama)**, and enable **Integra il rilevamento con Ollama locale**. Enter `I valori dopo «Matricola» sono identificativi dei dipendenti.` under **Istruzioni per Ollama**. Review whether the model proposes the code and the preview keeps the label. Next, replace the instruction with `Anonimizza il campo "Stato" lasciando l’intestazione.` and verify that the state value is masked and that `Stato:` remains visible. Turn off Ollama and verify that the instruction field is hidden. The automated tests verify the request payload and the category and source filters against a simulated Ollama response.

## Verification status

The HTTP workflow, four input cases, byte-for-byte recovery, and rejection of wrong passwords or modified exports were tested in Docker with synthetic data. Label preservation was verified with simulated Ollama suggestions. Inference with the actual model weights still needs verification. After building the image, run the detection regression tests with `docker compose run --rm --no-deps -T app python - < tests/test_detection_options.py`. The password retention change was checked with a JavaScript syntax check.
