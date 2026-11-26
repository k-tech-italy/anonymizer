# Versioning e rilasci

`VERSION` è la versione dell’app, visibile nel piè di pagina. Il progetto usa `MAJOR.MINOR.PATCH` e tag Git annotati con prefisso `v`, per esempio `v0.1.0`.

- **Patch** per correzioni compatibili.
- **Minor** per nuove funzionalità. Prima di `1.0.0`, le modifiche incompatibili vanno esplicitate nel changelog e comportano almeno un incremento minor.
- **Major** da `1.0.0` per cambiamenti incompatibili.

Per rilasciare una nuova versione:

1. Verifica il flusso che hai modificato e la compatibilità con i precedenti file di recupero se hai toccato quel formato.
2. Aggiorna `VERSION`. Nel [changelog](../CHANGELOG.md), sposta le modifiche dalla sezione **Non rilasciato** a una sezione con versione e data. Lascia aperta una nuova sezione **Non rilasciato**.
3. Registra il commit di rilascio e crea il tag corrispondente, ad esempio `git tag -a v0.1.1 -m "Anonymizer 0.1.1"`. Il tag deve puntare al commit con quel valore in `VERSION`.
4. Verifica il tag con `git show v0.1.1:VERSION` e `git log -1 v0.1.1`. Pubblica sul remoto solo quando richiesto.

Per ispezionare una versione storica senza cambiare il checkout corrente, usa `git worktree add --detach ../anonymizer-0.1.0 v0.1.0`. Il formato `anon-recovery-v1` ha un proprio identificatore. Un rilascio dell’app non richiede di modificarlo.
