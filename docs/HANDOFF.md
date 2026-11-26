# Passaggio di consegne

Per riprendere il lavoro con un’altra AI, apri il repository `anonymizer` e indica la modifica desiderata insieme a questi percorsi:

1. `AGENTS.md` per le istruzioni del repository.
2. `docs/PROJECT_CONTEXT.md` per architettura e decisioni.
3. `docs/HANDOFF.md` per avvio, verifica e limiti delle prove.
4. `VERSION`, `CHANGELOG.md` e `git log --oneline -8` per lo stato del codice.

## Avvio e controlli

Dalla root del repository:

```sh
docker compose config --quiet
node --check static/app.js
docker compose up --build
```

Apri `http://localhost:8080`. Per l’avvio con Ollama usa i comandi nel [README](../README.md).

Usa `esempi/scheda-cliente-fittizia.pdf` per il controllo manuale:

1. Elabora il PDF. Titolo, frase introduttiva e campi come `Nome:` devono rimanere leggibili. Le due occorrenze della stessa email devono usare lo stesso segnaposto.
2. Aggiungi `PROGETTO GIRASOLE` ai termini manuali e premi nuovamente **Elabora documento**. Il termine deve essere sostituito e il campo password deve rimanere compilato.
3. Scarica entrambi i file e ripristina l’originale. Confronta il PDF originale e quello ripristinato con `cmp originale.pdf ripristinato.pdf`, sostituendo i nomi con i percorsi effettivi. Una password errata o un’esportazione diversa deve produrre un errore.
4. Se modifichi l’estrazione o l’esportazione, ripeti il flusso con una scansione PDF, un DOCX con intestazione e tabella e un XLSX con intestazioni sensibili e valori numerici.

## Stato delle verifiche

Il flusso HTTP, i quattro casi di formato, il ripristino byte per byte e il rifiuto di password errate o documenti alterati sono stati provati in Docker con dati sintetici. La protezione delle etichette è stata verificata con proposte Ollama simulate. Le risposte del modello con i pesi effettivi restano da verificare. Il progetto non contiene una suite di test automatizzata. La verifica precedente della persistenza della password si è limitata al controllo sintattico di JavaScript.
