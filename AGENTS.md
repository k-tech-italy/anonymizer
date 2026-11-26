# Guida per agenti

- Leggi [il contesto del progetto](docs/PROJECT_CONTEXT.md) prima di modificare il comportamento e [il passaggio di consegne](docs/HANDOFF.md) per avvio e verifiche.
- Leggi `git status --short --branch` prima di intervenire. Conserva le modifiche già presenti nel workspace.
- Lavora con dati fittizi. Escludi documenti reali, file di recupero, password e credenziali da commit, log e materiale di test.
- Tieni il flusso base eseguibile in locale senza Ollama. Usa il profilo Docker già previsto per la LLM.
- Nel rilevamento preserva etichette e testo circostante. Usa l’esempio in `esempi/` per verificare le modifiche.
- Per modifiche al ripristino verifica l’apertura dei JSON già generati. La versione del formato di recupero è indipendente dalla versione dell’app.
- Aggiorna il [changelog](CHANGELOG.md) per modifiche visibili e i documenti di contesto quando cambiano flussi o vincoli. Per i rilasci segui [la procedura di versioning](docs/RELEASING.md).
