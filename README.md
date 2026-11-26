# Anonymizer

Webapp locale per pseudonimizzare PDF, documenti Word `.docx` e fogli Excel `.xlsx`. Il container espone l’app solo su loopback e il flusso ordinario funziona offline dopo il build.

## Avvio

Dalla cartella del progetto, con Docker e Docker Compose:

```sh
docker compose up --build
```

Apri [http://localhost:8080](http://localhost:8080). Il build iniziale scarica librerie, dati OCR e modello spaCy italiano. I documenti e le password caricati non vengono salvati in un database o in un volume. Per arrestare il servizio usa `docker compose down`.

## Pseudonimizzazione e ripristino

1. Carica un PDF, DOCX o XLSX fino a 12 MB e imposta una password di recupero di almeno 12 caratteri.
2. Controlla l’anteprima. Se trovi dati sfuggiti al rilevamento, inserisci frasi o termini, uno per riga, e ripeti l’elaborazione. I termini vengono cercati senza distinzione tra maiuscole e minuscole e con confini di parola.
3. Scarica il documento e il file `recupero.json`. Per condividere il risultato, invia solo il documento dopo averlo controllato. Conserva il JSON e la password separatamente.
4. In **Ripristina**, carica il documento pseudonimizzato scaricato e il suo JSON, quindi inserisci la password. Il ripristino restituisce i byte del file originale e un nome file normalizzato per il download.

Il JSON contiene una copia integrale dell’originale cifrata con AES-256-GCM. La chiave è derivata dalla password con scrypt e sale casuale. L’hash SHA-256 del documento pseudonimizzato autentica l’abbinamento: una modifica alla copia esportata impedisce il ripristino, anche se il testo appare identico. Il JSON può essere più grande del file originale. Una password forte protegge il JSON anche in caso di copia involontaria.

## OCR e rilevamento

Il rilevamento integra spaCy italiano e regole per email, codici fiscali, IBAN italiani, partite IVA, numeri di telefono italiani, indirizzi e date numeriche. In Excel vengono trattate anche le celle sotto intestazioni riconosciute nella prima riga, come **Nome**, **Cognome** e **Data di nascita**. Il riconoscimento di un dato dipende dal testo estratto e dal contesto. Verifica sempre l’anteprima, soprattutto per scansioni, dati clinici e campi senza intestazione. Ripetizioni rilevate con la stessa categoria e lo stesso valore ricevono lo stesso segnaposto nel documento.

Tesseract legge italiano e inglese. Viene usato sulle pagine PDF senza testo, con immagini o caratteri illeggibili. Puoi applicarlo a tutte le pagine PDF dal pannello delle opzioni. Il limite è 100 pagine PDF e 400.000 caratteri estratti.

I file vengono generati da zero a partire dal testo e dai valori elaborati:

- **PDF** — testo ricomposto in un nuovo PDF. Le immagini e l’impaginazione originale vengono omesse.
- **Word** — paragrafi, testo delle tabelle, intestazioni e piè di pagina confluiscono nel corpo di un nuovo DOCX. Foto, note, commenti e formattazione vengono omessi.
- **Excel** — conserva le coordinate delle celle dei fogli di calcolo e i valori disponibili. I fogli ricevono nomi generici. Formule, formattazione, grafici e commenti vengono omessi. Una formula compare solo come valore già calcolato e salvato nel file originale.

L’OCR è disponibile per il PDF. Per elaborare il testo contenuto in immagini di Word o Excel, esporta prima le pagine interessate come PDF.

## Modello linguistico locale opzionale

Per aggiungere la rilevazione contestuale di Ollama, scarica una volta il modello Qwen 2.5 da 1,5 miliardi di parametri e poi attiva il profilo dedicato:

```sh
docker compose run --rm model-download
docker compose --profile llm up --build
```

Spunta **Integra il rilevamento con Ollama locale** nel modulo. L’app usa solo proposte verificabili nel testo e mantiene le regole e spaCy attivi. Questa modalità supporta fino a 24.000 caratteri estratti. Il download del modello richiede Internet. Durante l’elaborazione Ollama è su una rete Docker interna e non espone porte sull’host. Il volume `models` conserva i pesi del modello. Per arrestare entrambi i servizi usa `docker compose --profile llm down`.

## Versioni e passaggio di consegne

La versione corrente è in [VERSION](VERSION) e compare nel piè di pagina dell’app. Le modifiche per versione sono nel [changelog](CHANGELOG.md).

- [Contesto del progetto](docs/PROJECT_CONTEXT.md) per architettura, flussi e decisioni.
- [Passaggio di consegne](docs/HANDOFF.md) per riprendere il progetto e verificare il comportamento.
- [Istruzioni per agenti](AGENTS.md) e [procedura di rilascio](docs/RELEASING.md).
