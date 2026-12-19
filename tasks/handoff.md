# Remediation Hetzner · 19 dicembre 2026

## Objective
Rilascio autorizzato su Main con MemberStatus e log applicativi. Preservare Evolution, sessioni e DB condiviso.

## Completed work
Restic v2 su Storage Box attivo, repository relativo restic. Snapshot history 176390a7 e release db4b7273. Verifica indipendente integrale e restore PG 16.12 riusciti. Rimossi solo i 22 archivi autorizzati, recuperati 4.161.740.800 byte. Rimossa la copia PC. Timer giornaliero attivo e vecchio cron sospeso. Retention locale tre giornalieri, esterna 14/8/12 solo daily. Protette le immagini precedenti e correnti. Attestazione root valida, 18,073 GB disponibili. Video worker healthy con log limitati.

## Modified files
Workflow, deploy, migrazione MemberStatus, benchmark, guardie, backup, monitor, override Compose, test, istruzioni e documenti accumulati. Vedi INFRASTRUCTURE_REMEDIATION_REPORT.md.

## Key decisions
Titolare ha interrotto le prove individuali storiche. Per la rimozione valgono SHA-256 dei 22 file e ripristino del set corrente. Conservare storia esterna, due set di rollback e copie di riconciliazione del 15. Non attivare log DB o Evolution in questa finestra. Nessun riallineamento globale.

## Remaining tasks
Controllare esito Actions, head, conteggi, canary, log e identità dei servizi esclusi. Confermare custodia offline password con il titolare.

## Test results
482 pack e 2.321 file verificati. 87 e 31 tabelle, zero indici invalidi o vincoli non convalidati. Prove mirate di retention, configurazione e deploy superate. Nessun dato di produzione nel progetto.

## Blockers
Nessun blocco per il rilascio autorizzato. In attesa dell'esito del workflow.
