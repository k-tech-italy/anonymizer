# Contesto del progetto

Anonymizer è un’app in italiano per condividere copie pseudonimizzate di PDF, DOCX e XLSX mantenendo un percorso di recupero locale. Il risultato può contenere identificativi residui. L’anteprima e i termini aggiuntivi consentono all’utente di rivedere il rilevamento.

## Componenti e flusso

| File | Responsabilità |
| --- | --- |
| `app.py` | Flask, convalida dei caricamenti e richieste da origine locale, anteprima, risposte e download. |
| `documents.py` | Estrazione PDF con PyMuPDF e Tesseract, lettura Word e Excel, generazione di copie da zero. |
| `detector.py` | Campi riconosciuti, regole, spaCy italiano, termini dell’utente e proposte opzionali di Ollama. |
| `recovery.py` | Cifratura dell’originale e verifica dell’abbinamento con l’esportazione. |
| `templates/index.html`, `static/` | Interfaccia, anteprima, gestione moduli e download. |
| `Dockerfile`, `compose.yaml` | Runtime Waitress, binding a loopback, profili Ollama e download modello. |

`POST /api/anonymize` riceve un multipart con documento, password, termini e opzioni. Estrae i segmenti, sostituisce i valori, genera un nuovo file e ritorna un JSON con anteprima, conteggio e i due file codificati in Base64. `POST /api/restore` riceve l’esportazione, il JSON di recupero e la password e restituisce l’originale come download. Entrambi i POST richiedono l’header `Origin` corrispondente all’origine locale.

## Decisioni e vincoli

- L’app usa una copia integrale cifrata dell’originale, così il recupero conserva anche elementi e layout omessi durante l’esportazione. Il formato attuale è `anon-recovery-v1`, con AES-256-GCM e chiave derivata da scrypt. SHA-256 dell’esportazione entra nei dati autenticati, quindi il file esatto va conservato.
- PDF e DOCX ricostruiscono il testo con layout semplificato. XLSX conserva le coordinate e i valori disponibili, con nomi di fogli generici. I nuovi file evitano di ereditare immagini, commenti, metadati e allegati dall’originale.
- Tesseract legge italiano e inglese e opera sui PDF. I limiti principali sono 12 MB per l’originale, 100 pagine PDF, 400.000 caratteri estratti e 24.000 caratteri in modalità Ollama.
- Le etichette riconosciute, come `Nome:`, restano visibili. Il rilevamento con Ollama integra le regole e spaCy e usa soltanto proposte verificabili nel testo entro i filtri del rilevatore.
- Il modulo di pseudonimizzazione mantiene la password nel campo durante la rielaborazione. Il codice dell’app non la scrive nello storage del browser o in un database.
