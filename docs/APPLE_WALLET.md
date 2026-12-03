# Apple Wallet per le tessere ASSONAM

Il pass è disponibile per le tessere attive nell’area socio, sulla conferma di emissione o pagamento e nell’email che consegna la tessera. I download richiedono la sessione del socio selezionato oppure un link dedicato firmato che scade dopo 30 minuti dalla conferma o sette giorni dall’invio. Il socio può scaricare la tessera anche dopo la scadenza del link, accedendo all’area riservata finché la tessera resta valida. La pagina Pienissimo restituisce il download al socio autenticato titolare della tessera. Per un inserimento con sola email la consegna avviene attraverso il messaggio inviato al socio.

## Configurazione

Collocare i tre file PEM già generati in `secrets/apple_wallet/` nella root del repository. Sul server il percorso esatto è `$APP_PATH/secrets/apple_wallet/`.

| File sul server, relativo alla root | Percorso nel container |
| --- | --- |
| `secrets/apple_wallet/pass.pem` | `/run/secrets/apple_wallet/pass.pem` |
| `secrets/apple_wallet/private.key` | `/run/secrets/apple_wallet/private.key` |
| `secrets/apple_wallet/wwdr.pem` | `/run/secrets/apple_wallet/wwdr.pem` |

Conservare la directory con permessi `0700` e la chiave RSA PEM con permessi `0600` sul server Linux. I tre file rimangono sul server. L’override Compose monta la directory in sola lettura per il backend e il worker che può accodare le email di emissione. L’app controlla il certificato WWDR G4, la catena del certificato foglia, la validità temporale, i due identificativi e la corrispondenza della chiave.

Aggiungere queste impostazioni all’ambiente di esecuzione. La funzione è disattivata per impostazione predefinita.

```dotenv
APPLE_WALLET_ENABLED=true
APPLE_PASS_TYPE_ID=pass.it.assonam.tessere
APPLE_TEAM_ID=7XP2552ZN7
APPLE_ORGANIZATION_NAME=ASSO.N.A.M.
APPLE_PASS_CERT_PATH=/run/secrets/apple_wallet/pass.pem
APPLE_PASS_KEY_PATH=/run/secrets/apple_wallet/private.key
APPLE_WWDR_CERT_PATH=/run/secrets/apple_wallet/wwdr.pem
```

Il deploy Hetzner legge `APPLE_WALLET_ENABLED` dalle variabili di GitHub Actions, monta la directory con l’override Compose e verifica le credenziali di firma prima di sostituire il servizio web. Gli identificativi e il nome possono essere impostati come variabili GitHub Actions omonime. Gli stessi valori sono già i predefiniti. Impostare `BASE_URL` sul dominio pubblico HTTPS del gestionale e servire frontend e API sotto lo stesso dominio.

Il link di download contiene una credenziale a scadenza. Configurare il reverse proxy e qualsiasi servizio di telemetria per omettere il percorso completo delle richieste `/api/cards/{token}/wallet/apple` e oscurare questo segmento nelle tracce. Uvicorn gira già con gli access log disattivati. Con Nginx si può escludere il percorso dall’access log esistente con un `map`, da dichiarare nel contesto `http` e usare con `if=$assonam_log_request` nella direttiva `access_log` del sito.

```nginx
map $uri $assonam_log_request {
    default 1;
    ~^/api/cards/[^/]+/wallet/apple$ 0;
}
```

Per un avvio manuale contro il database del deployment, usare gli stessi file Compose per migrazione e avvio. Includere anche gli eventuali override già in uso per quel deployment.

```sh
docker compose -f docker-compose.yml -f docker-compose.apple-wallet.yml build web
docker compose -f docker-compose.yml -f docker-compose.apple-wallet.yml run --rm migrate
docker compose -f docker-compose.yml -f docker-compose.apple-wallet.yml up -d web membership-payments-worker
python -m pytest -q tests/test_apple_wallet.py tests/test_apple_wallet_delivery.py tests/test_google_wallet.py
npm --prefix frontend run build
```

La migrazione `20261201_01_apple_wallet` aggiunge quattro colonne nullable a `organizations` per titolo e colori del pass. Pillow e cryptography sono già nelle dipendenze del progetto. Il numero di serie deriva dagli identificativi già persistiti di associazione, socio, namespace, anno e numero tessera.

## Personalizzazione e collaudo

In **Org Admin → Associazione** le sezioni Apple Wallet e Google Wallet mostrano un’anteprima della grafica usata per una nuova tessera 2027. I valori vuoti ereditano il design dell’associazione configurato in **Tessere → Design**, oppure Oro diagonale per le nuove tessere standard 2027. Apple Wallet permette di impostare titolo, sfondo, colore del testo e colore delle etichette. Google Wallet permette di impostare titolo, sfondo, logo e immagine principale. I due asset Google si possono rimuovere per tornare alla grafica ereditata.

Su iOS 27 la grafica adattata appare come sfondo del pass Poster Generic. Il pass include il layout Generic con i marchi e la palette per le versioni precedenti di iOS. Google Wallet usa il layout Generic con logo dimensionato per il ritaglio circolare e immagine principale. PNG, JPEG e SVG locali vengono adattati mantenendo le proporzioni. I nomi, l’associazione, l’anno, il numero tessera e il QR sono campi dei pass. [Layout Poster Generic di Apple](https://developer.apple.com/documentation/walletpasses/creating-a-poster-generic-pass) · [Linee guida per le immagini di Google Wallet](https://developers.google.com/wallet/generic/resources/brand-guidelines).

Il marchio Oro diagonale è in rilievo nel poster Apple e nell’immagine principale di Google Wallet, con la scritta ASSO.N.A.M. sotto. Il formato Apple compatto mostra il simbolo nella miniatura sui dispositivi che la visualizzano. Su Google, il layout nativo può mostrare l’iniziale dell’associazione nell’intestazione. I riflessi e la texture sono parte dei file PNG. Il link Google Wallet contiene gli identificativi della classe e del pass già registrato via API, così la lunghezza resta entro il limite raccomandato. [Layout Google Wallet](https://developers.google.com/wallet/reference/rest/v1/genericobject) · [Link di salvataggio Google Wallet](https://developers.google.com/wallet/generic/web).

Il QR nativo dei due Wallet usa un URL breve `/q/<token>` con gli stessi identificativi di verifica e una firma HMAC-SHA-256 completa. Il verificatore pubblico e i lettori presenze accettano anche i QR già emessi. I pass Apple ricevono il nuovo QR al successivo download e gli oggetti Google Wallet già registrati lo ricevono tramite la sincronizzazione.

1. In un ambiente HTTPS con i certificati installati, salvare titolo e colori nell’area org admin. Emettere una tessera di collaudo e aprire la conferma in Safari su iPhone.
2. Toccare il badge Apple, verificare l’anteprima e aggiungere il pass. Controllare i due marchi con un logo PNG del circolo, titolo, colori, socio, numero, anno e scadenza.
3. Aprire l’email di consegna su iPhone e ripetere dall’area socio. Eseguire ogni prova anche da una sessione indipendente per collaudare il link pubblico firmato.
4. Scansionare il QR dal pass con lo scanner ASSONAM. Ripetere dopo l’annullamento della tessera di collaudo e verificare il rifiuto lato server.
5. Aprire lo stesso pass due volte e controllare che Wallet riconosca la stessa tessera. Provare una seconda tessera per verificare che rimanga distinta. [Distribuzione e aggiornamento di un pass](https://developer.apple.com/documentation/walletpasses/distributing-and-updating-a-pass).

La suite automatica genera certificati di test e verifica l’archivio, i checksum e la firma CMS con OpenSSL quando `openssl` è nel `PATH`. Il collaudo su iPhone richiede i certificati ASSONAM e un dispositivo compatibile.

## Aggiornamenti dei pass installati

Questa versione distribuisce pass statici. Un nuovo download della stessa tessera mantiene il numero di serie e include i dati correnti. Per aggiornare in push i pass già installati servono un Web Service PassKit pubblico in HTTPS, registrazioni persistenti di pass e dispositivi, token di autenticazione revocabili, una coda per gli eventi di modifica e la connettività del worker verso APNs con la credenziale Pass Type ID. Serve un collaudo APNs su dispositivo prima di abilitare la registrazione nelle tessere distribuite. La verifica QR sul server riflette lo stato della tessera anche quando il pass installato risale a un download precedente. [Web Service PassKit](https://developer.apple.com/documentation/walletpasses/adding-a-web-service-to-update-passes).

## File dell’implementazione

- Nuovi servizi in `app/services/apple_wallet.py` e `app/services/apple_wallet_delivery.py`, migrazione in `alembic/versions/20261201_01_apple_wallet.py` e test in `tests/test_apple_wallet.py` e `tests/test_apple_wallet_delivery.py`.
- Backend modificato in `app/config.py`, `app/models.py`, `app/email_templates/member_card_email.py`, nei router `ingest_pienissimo.py`, `join.py`, `member.py`, `org_admin.py` e `public.py`, e nei servizi `card_verification.py`, `integration_issuer.py`, `member_card_delivery.py`, `member_onboarding.py` e `membership_payments.py`. Verifiche aggiornate in `tests/test_membership_payments_sumup.py`, `tests/test_member_card_verification.py` e `tests/test_member_onboarding.py`.
- Nuovo componente `frontend/src/components/cards/AppleWalletButton.tsx` con relativo test e badge italiani in `frontend/public/apple-wallet-badge-it.svg` e `frontend/public/apple-wallet-badge-it.png`. [Linee guida per il badge](https://developer.apple.com/wallet/add-to-apple-wallet-guidelines/).
- Frontend modificato in `frontend/src/lib/api.ts`, `frontend/src/lib/perf.ts`, le pagine `Iscrizione.tsx`, `IscrizionePagamentoEsito.tsx`, `MemberOnboarding.tsx`, `PienissimoThankYouPage.tsx`, `dashboard/DashboardHome.tsx` e `org-admin/OrgAdminSettings.tsx`. Test di completamento, onboarding, dashboard e impostazioni nelle corrispondenti pagine.
- Nuovi `.env.example` e `docker-compose.apple-wallet.yml`. Configurazione di deploy aggiornata in `docker-compose.yml`, `.github/workflows/deploy-hetzner.yml`, `scripts/prepare_deploy_bundle.py`, `scripts/deploy_remote.sh`, `.gitignore` e `.dockerignore`. Istruzioni in `secrets/README.md`, `tasks/todo.md` e questa guida.
