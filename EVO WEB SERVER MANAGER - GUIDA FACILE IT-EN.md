# EVO WEB SERVER MANAGER
## Versione / Version 1.6.1 — EVO 0.10.2
## Guida facile passo passo / Easy step-by-step guide

Questa guida spiega come installare e configurare **EVO Web Server Manager**. Non è la guida del Server Launcher Kunos.

This guide explains how to install and configure **EVO Web Server Manager**. It is not a guide for the Kunos Server Launcher.

---

# ITALIANO

## Aggiornamento 1.6.1: prima apertura e nuove funzioni

1. Ferma tutti i server e il motore della vecchia installazione.
2. Se mantieni la stessa cartella, usa l'installer 1.6.1. I dati restano nella loro posizione originale.
3. Se preferisci una nuova cartella, rimuovi prima il vecchio servizio Windows tramite il vecchio pannello. Estrai i due nuovi eseguibili nella nuova cartella, apri Control Panel e scegli **Yes** alla richiesta di importazione. Seleziona la vecchia cartella. Vengono copiati configurazione, server, cataloghi mod, risultati e log. La vecchia cartella non viene cancellata. Verifica eventuali percorsi esterni e comandi manuali. Riabilita la modalità servizio se necessario.
4. Aggiorna il dedicated da Steam, apri la Dashboard con il nuovo Engine, ferma tutti i server e premi **Sync Dedicated Server Files**. I server attivi vengono saltati. Vengono aggiornati solo i file ufficiali, mantenendo le auto personalizzate. Le copie di sicurezza finiscono in `dedicated_backups`.
5. Apri Settings: seleziona **Free Roam**, Eifel e un punto di partenza. Scegli orario, quantità e comportamento del traffico e collisioni. Con la 0.10.2 scegli **Random spawn point** per distribuire i piloti tra i parcheggi, oppure mantieni un punto fisso. Imposta **Max Players** separatamente: fino a 500 se supportati, oltre 24 è sperimentale.
6. Per Race Weekend scegli **Start Mode** (Standing Grid, Rolling Start Short, Rolling Start Full).
7. In **Driving Assists** scegli Free (scelta del pilota), Off oppure On, e imposta stabilità e danni secondo la scala del launcher.
8. Per una sessione LAN seleziona Local server; il manager aggiunge `-no_lobby`.
9. Usa **Export session results as JSON** se desideri salvare i risultati delle sessioni.

Il log in tempo reale rimane nel percorso configurato; prima di ciascun avvio il log precedente viene copiato in `servers\server_X\log_history`. La copia mantiene lo storico anche quando Kunos azzera il file durante il riavvio.

Per una nuova mod, in Settings trovi **Import Car Mod**. Copia il pacchetto nella cartella mostrata dal pannello (quella del profilo Windows che esegue Engine), ferma il server, seleziona il pacchetto e premi Import installed mod. Seleziona poi le nuove vetture nell'elenco e salva. Non occorre più modificare manualmente `cars.json` per i pacchetti supportati.

## 1. Cosa ti serve

Prima di iniziare assicurati di avere:

- Windows 10 o Windows 11.
- Steam installato.
- **Assetto Corsa EVO Dedicated Server** installato da Steam.
- I due file del nostro programma nella stessa cartella:
  - `EVO Web Server Manager Control Panel.exe`
  - `EVO Web Server Manager Engine.exe`

Non mettere il programma in una cartella temporanea. Usa una posizione definitiva e scrivibile, per esempio:

`C:\EVO Web Server Manager`

oppure:

`C:\Users\TUO_NOME\Desktop\EVO Web Server Manager`

Non spostare o rinominare la cartella dopo aver installato il servizio Windows.

## 2. Aggiornamento da una vecchia versione

1. Ferma i server dall'interfaccia web.
2. Apri il vecchio pannello e premi **Stop Engine**.
3. Avvia il file di installazione della nuova versione.
4. Seleziona la cartella della vecchia versione.
5. Conferma l'aggiornamento.

L'installazione mantiene:

- impostazioni dell'applicazione;
- server creati;
- configurazioni;
- risultati;
- file di log.

### Riavvio dopo l'aggiornamento alla 1.6.1 — sequenza obbligatoria

Una volta completata l'installazione, segui questi passaggi nell'ordine indicato:

1. Apri soltanto **EVO Web Server Manager Control Panel.exe**.
2. Conferma il mantenimento delle impostazioni esistenti. Se hai scelto una nuova cartella, completa prima l'importazione della vecchia installazione.
3. Verifica la modalità di avvio. Se utilizzavi il servizio Windows, lascia attiva **Run Engine as a Windows service before user sign-in**. Nella stessa cartella il servizio rimane registrato; in una nuova cartella deve essere nuovamente installato dal Control Panel dopo la rimozione del vecchio servizio.
4. Premi **Save Settings**.
5. Premi **Start / Restart Engine**.
6. Se Windows chiede l'autorizzazione amministratore, conferma. Attendi che lo stato del motore o del servizio risulti attivo.
7. Premi **Open Web Interface** e accedi alla Dashboard.
8. Aggiorna **Assetto Corsa EVO Dedicated Server** tramite Steam, se non è già aggiornato. Verifica che tutti i server di gioco siano fermi.
9. Dalla Dashboard premi **Sync Dedicated Server Files**. Attendi il completamento e controlla che ogni server sia stato sincronizzato; quelli ancora attivi vengono saltati.
10. Premi **Start** sui server desiderati e verifica che rimangano **RUNNING**. Se vuoi ripristinarli automaticamente ai successivi avvii, lascia attiva **Restore previously running servers on startup**.

**IMPORTANTE: non aprire manualmente EVO Web Server Manager Engine.exe.** Il Control Panel avvia il motore nella modalità corretta. Dopo l'avvio puoi chiudere il Control Panel: il motore, il pannello web e i server di gioco rimangono attivi. Non occorre riavviare Windows.

## 3. Prima apertura

1. Apri `EVO Web Server Manager Control Panel.exe`.
2. Se Windows mostra SmartScreen, premi **Ulteriori informazioni** e poi **Esegui comunque**, soltanto se il file proviene dalla release ufficiale.
3. Compila i campi descritti qui sotto.

### Login password

Inserisci la password necessaria per entrare nell'interfaccia web.

- Usa una password lunga e non facile da indovinare.
- Non lasciare la password predefinita se il pannello sarà raggiungibile da Internet.

### EVO Dedicated Server folder

1. Premi **Browse**.
2. Seleziona la cartella in cui Steam ha installato Assetto Corsa EVO Dedicated Server.

Il percorso normalmente è simile a:

`C:\Program Files (x86)\Steam\steamapps\common\Assetto Corsa EVO Dedicated Server`

Devi selezionare la cartella che contiene l'eseguibile del dedicated server.

### Base path

- Per il normale accesso tramite `IP pubblico:porta`, lascia questo campo **vuoto**.
- Compilalo soltanto se utilizzi volontariamente un reverse proxy con un sottopercorso.
- In quel caso, un valore come `/evo` deve iniziare con `/`.

La maggior parte degli utenti deve lasciarlo vuoto.

### Public URL

È l'indirizzo completo che gli utenti apriranno da Internet. Nel caso più comune inserisci il tuo IP pubblico e la porta web del manager, per esempio:

`http://93.45.123.10:5000`

Sostituisci `93.45.123.10` con il tuo vero IP pubblico. Se usi il programma soltanto sul PC del server, puoi lasciare il campo vuoto.

Se il tuo IP pubblico cambia periodicamente, puoi utilizzare un servizio Dynamic DNS e ottenere un indirizzo simile a `http://nomeserver.ddns.net:5000`.

## 4. Spunte del pannello

### Disable web authentication

Lascia questa spunta **disattivata**. Se la attivi, chiunque raggiunga il sito potrà aprire il pannello senza password.

Usala soltanto se disponi già di un altro sistema di autenticazione oppure su una rete locale fidata.

### Restore previously running servers on startup

Attiva questa opzione se vuoi riavviare automaticamente, insieme al motore, i server che erano attivi prima dello spegnimento.

Questa è l'opzione da usare se, dopo un riavvio di Windows, vuoi ritrovare attivi sia l'interfaccia web sia i server di gioco.

### Enable server watchdog

Attiva questa opzione per controllare i server avviati. Se un server si chiude inaspettatamente, il watchdog tenta di riavviarlo per un massimo di due volte nella finestra di controllo configurata.

Il watchdog non deve riavviare un server fermato volontariamente dal pulsante **Stop**.

### Start Engine with Windows after user sign-in

Usa questa modalità se sul PC viene effettuato automaticamente l'accesso a Windows.

- Il motore parte soltanto dopo l'accesso dell'utente.
- Non funziona mentre Windows è ancora fermo sulla schermata della password.

### Run Engine as a Windows service before user sign-in

È la modalità consigliata per un PC server che deve funzionare anche senza accesso dell'utente.

1. Attiva la spunta.
2. Premi **Save Settings**.
3. Accetta la richiesta di amministratore di Windows.
4. Premi **Start / Restart Engine**.

Le due modalità di avvio automatico sono alternative: scegline una sola.

## 5. Salvare e avviare

1. Premi **Save Settings**.
2. Premi **Start / Restart Engine**.
3. Attendi alcuni secondi.
4. Premi **Open Web Interface**.

Sul PC locale l'indirizzo normalmente è:

`http://127.0.0.1:5000`

Se hai impostato `/evo` come Base path, sarà:

`http://127.0.0.1:5000/evo`

La chiusura del Control Panel non ferma il motore, il sito o i server.

## 6. Creare il primo server

1. Apri l'interfaccia web.
2. Inserisci la password.
3. Premi **Add Server**.
4. Apri **Settings** sul nuovo server.
5. Compila almeno:
   - nome server;
   - porta TCP;
   - porta UDP;
   - porta HTTP;
   - numero massimo di piloti;
   - tipo di evento;
   - pista;
   - auto;
   - durata delle sessioni;
   - meteo.
6. Premi **Save Settings**.
7. Torna alla Dashboard.
8. Premi **Start** sul server.

## 7. Porte: regola fondamentale

Ogni server deve avere porte diverse dagli altri server e dagli altri programmi.

Esempio corretto:

| Server | TCP | UDP | HTTP |
|---|---:|---:|---:|
| Server 1 | 9700 | 9700 | 8080 |
| Server 2 | 9701 | 9701 | 8081 |
| Server 3 | 9702 | 9702 | 8082 |

TCP e UDP possono avere lo stesso numero sullo stesso server perché sono protocolli diversi. Due server, invece, non devono utilizzare la stessa combinazione.

Se il server deve essere pubblico, apri/inoltra sul router le porte TCP e UDP del server verso l'indirizzo IP locale del PC. Non aprire porte a caso e assegna al PC un IP locale stabile.

## 8. Impostazioni importanti del server

### Dedicated log file path

Lascia il percorso predefinito creato dal programma:

`servers\server_X\serverConfig\Assetto Corsa EVO Server.txt`

Ogni server deve avere il proprio file. Il log serve per diagnosticare crash e per i programmi esterni che leggono dati dal dedicated server.

### Additional dedicated server arguments

Lascia questo campo vuoto se non sai esattamente cosa inserire. Un argomento non valido può impedire l'avvio del server.

### Mandatory pit stop

Usa questa funzione soltanto con una gara a tempo compatibile. Configurazioni non supportate dal dedicated server possono causare un arresto immediato.

## 9. Copiare un server esistente

Usa il pulsante di clonazione/copia sul server che vuoi duplicare.

Il nuovo server copia pista, auto, meteo, gara e sessioni, ma riceve:

- un nuovo identificativo;
- nuove porte;
- un nuovo percorso di log;
- uno stato di esecuzione separato.

Controlla sempre le porte prima del primo avvio.

## 10. Pulsanti della Dashboard

- **Open**: apre la pagina del server.
- **Settings**: modifica la configurazione.
- **Start**: avvia un solo server.
- **Stop**: ferma un solo server.
- **Command**: mostra o copia il comando generato.
- **Start All Servers**: avvia tutti i server.
- **Stop All Servers**: ferma tutti i server.
- **Sync Dedicated Server Files**: aggiorna nei server gestiti i file necessari provenienti dalla cartella Kunos configurata.

Non usare **Sync Dedicated Server Files** mentre stai aggiornando manualmente i file del dedicated server.

## 11. Accesso da Internet

Il programma ascolta normalmente sulla porta web TCP `5000`. Il metodo più semplice consiste nel pubblicare direttamente questa porta.

1. Assegna al PC server un indirizzo IP locale fisso, per esempio `192.168.1.50`.
2. Entra nel pannello del router.
3. Crea una regola di inoltro porte, chiamata anche Port Forwarding o Virtual Server.
4. Imposta protocollo **TCP**.
5. Imposta porta esterna `5000` e porta interna `5000`.
6. Come dispositivo o IP di destinazione scegli il PC server, per esempio `192.168.1.50`.
7. Salva la regola.
8. Nel Control Panel lascia **Base path vuoto**.
9. In **Public URL** inserisci `http://TUO_IP_PUBBLICO:5000`.
10. Prova l'indirizzo da uno smartphone con Wi-Fi disattivato.

La porta web può essere diversa da `5000`, ma il numero configurato nel programma, nel router e nell'indirizzo pubblico deve essere sempre lo stesso.

> Importante: l'accesso diretto tramite `http://IP:porta` non cifra password e traffico. Usa una password dedicata e robusta, non riutilizzata altrove. Per maggiore sicurezza puoi installare successivamente HTTPS tramite un reverse proxy.

### Alternativa avanzata: dominio, HTTPS e Caddy

Caddy è facoltativo. Serve soltanto a chi vuole utilizzare un dominio, HTTPS oppure un indirizzo con sottopercorso.

Esempio con sottopercorso `/evo`:

```caddy
miosito.it {
    handle_path /evo/* {
        reverse_proxy 127.0.0.1:5000
    }
}
```

Soltanto in questo caso imposta:

- Base path: `/evo`
- Public URL: `https://miosito.it/evo`

La configurazione reale può cambiare in base a dominio, certificato e rete. Non disattivare mai l'autenticazione web su un sito pubblico.

## 12. Creare e avviare un server con auto moddate

Questa procedura riguarda le mod auto in formato `.kspkg` supportate dalle versioni recenti di Assetto Corsa EVO Dedicated Server.

### Passaggio 1 - Ferma il server da modificare

1. Apri la Dashboard di EVO Web Server Manager.
2. Trova il server interessato.
3. Se è attivo, premi **Stop**.
4. Attendi che lo stato diventi **STOPPED**.

Non aggiungere o sostituire una mod mentre il server è in esecuzione.

### Passaggio 2 - Copia la mod sul PC server

Se usi **Avvio diretto** oppure **Avvio dopo l'accesso a Windows**:

1. Premi `Win + R`.
2. Incolla `%USERPROFILE%\Saved Games\ACE-Server\mods`.
3. Premi Invio.
4. Crea la cartella se non esiste.
5. Copia dentro il file `.kspkg`.

Se usi **Run Engine as a Windows service before user sign-in**:

1. Apri Esplora file come amministratore.
2. Vai in `C:\Windows\System32\config\systemprofile\Saved Games\ACE-Server\mods`.
3. Crea le cartelle mancanti.
4. Copia dentro il file `.kspkg`.
5. Conferma la richiesta di amministratore.

Se non sei sicuro della modalità utilizzata, conserva lo stesso identico file in entrambe le cartelle. Non tenere due versioni differenti della stessa mod.

### Passaggio 3 - Seleziona l'auto moddata nel nostro pannello

1. Torna alla Dashboard.
2. Premi **Settings** sul server.
3. Vai all'elenco **Cars**.
4. Cerca il nome dell'auto moddata.
5. Metti la spunta accanto all'auto.
6. Premi **Save Settings**.

Il nostro programma deve conoscere il preset meccanico interno della mod. Se l'auto non compare nell'elenco, non inventare un nome e non selezionare una vettura simile: quella mod non è ancora registrata nei dati del manager.

In questo caso occorre aggiungere al file `servers\server_X\cars.json` il preset meccanico realmente contenuto nel `.kspkg`, quindi aggiungere lo stesso preset all'elenco `cars` del server. Questa operazione è tecnica: usa la funzione di importazione mod, quando presente nella versione installata, oppure richiedi l'aggiunta del pacchetto al supporto del progetto. Un preset errato fa chiudere il server.

### Passaggio 4 - Avvia e controlla il server

1. Torna alla Dashboard.
2. Premi **Start**.
3. Aspetta almeno un minuto.
4. Controlla che lo stato rimanga **RUNNING**.
5. Apri il log dedicato indicato nelle impostazioni del server.
6. Cerca il nome tecnico del preset della mod.
7. Cerca una riga simile a `Sha unique content: ...`.
8. Verifica che nel log compaiano `Listening to TCP`, `Listening to UDP` e `Websocket status changed: CONNECTED`.

La presenza di `Sha unique content` conferma che il dedicated server ha calcolato l'identificativo dei contenuti personalizzati utilizzati dalla sessione.

### Passaggio 5 - Installa la stessa mod sui PC dei piloti

Ogni pilota deve:

1. Chiudere Assetto Corsa EVO.
2. Premere `Win + R`.
3. Incollare `%USERPROFILE%\Saved Games\ACE\mods`.
4. Creare la cartella se non esiste.
5. Copiare lo stesso identico file `.kspkg` usato dal server.
6. Riavviare il gioco e collegarsi al server.

Il nome del file non basta: il contenuto deve essere identico. Se server e pilota hanno versioni differenti, il controllo SHA può impedire l'accesso.

### Aggiornare una mod già utilizzata

1. Ferma il server dal nostro pannello.
2. Elimina la vecchia versione del `.kspkg` dalle cartelle mod del server.
3. Copia la nuova versione.
4. Distribuisci lo stesso nuovo file a tutti i piloti.
5. Controlla che il preset non sia cambiato.
6. Avvia nuovamente il server e ricontrolla il log.

### Controllo rapido delle mod

- [ ] Server fermato prima della copia.
- [ ] `.kspkg` nella cartella corretta per la modalità di avvio.
- [ ] Auto moddata visibile e selezionata nelle impostazioni.
- [ ] Impostazioni salvate.
- [ ] Nel log compare il preset corretto.
- [ ] Nel log compare `Sha unique content`.
- [ ] Server ancora RUNNING dopo almeno un minuto.
- [ ] Stesso identico `.kspkg` installato da ogni pilota.

## 13. Controllo finale

- [ ] I due eseguibili sono nella stessa cartella.
- [ ] La cartella Kunos selezionata è corretta.
- [ ] La password web è stata cambiata.
- [ ] Il motore risulta attivo.
- [ ] L'interfaccia locale si apre.
- [ ] Ogni server usa porte proprie.
- [ ] Ogni server usa un file di log proprio.
- [ ] Le impostazioni sono state salvate.
- [ ] Il server rimane RUNNING per almeno un minuto.
- [ ] Se vuoi l'avvio completo dopo un riavvio, è attivo anche Restore previously running servers.

## 14. Problemi comuni

### L'interfaccia non si apre

- Premi **Start / Restart Engine**.
- Controlla che la porta 5000 non sia usata da un altro programma.
- Prova l'indirizzo locale prima di quello pubblico.

### Dopo il riavvio parte il sito ma non partono i server

Attiva **Restore previously running servers on startup**. I server devono essere stati attivi quando il motore è stato arrestato correttamente.

### Il server parte e poi si spegne

- Controlla il file di log dedicato.
- Verifica che le porte non siano già occupate.
- Controlla gara, pit stop obbligatorio e argomenti aggiuntivi.
- Verifica che i file Kunos siano aggiornati.

### Il servizio Windows non parte

- Non spostare la cartella dopo l'installazione del servizio.
- Apri il Control Panel e premi **Start / Restart Engine**.
- Accetta la richiesta di amministratore.
- Se necessario, disattiva la modalità servizio, salva, poi riattivala e salva nuovamente.

### Continuo a tornare alla pagina di accesso

- Controlla che browser e reverse proxy accettino i cookie.
- Verifica che Base path e Public URL corrispondano all'indirizzo realmente utilizzato.
- Cancella i cookie del sito e accedi di nuovo.

---

# ENGLISH

## Version 1.6.1: first launch and new features

1. Stop all servers and the old Engine.
2. For an in-place update, run the v1.6.1 installer. Existing data stays where it is.
3. For a new folder, first remove the old Windows service via the old Control Panel. Extract both executables into the new folder and open Control Panel. Choose **Yes** to import, select the old folder. Settings, servers, mod catalogues, logs and results are copied; the old folder is not deleted. Review external paths and manual command overrides. Re-enable Service mode if needed.
4. After updating the official dedicated server via Steam, open the new Dashboard, stop all servers and click **Sync Dedicated Server Files**. Running servers are skipped. Only official files are updated; custom car entries are retained. Rollback copies are stored in `dedicated_backups`.
5. Select **Free Roam**, Eifel and a spawn location in Settings. Set time, traffic behaviour, quantity and collisions. On 0.10.2+ choose **Random spawn point** to spread arrivals across parking areas or keep a fixed location. Set **Max Players** separately: up to 500 when supported, experimental above 24.
6. For Race Weekend select **Start Mode** (Standing Grid, Rolling Start Short, Rolling Start Full).
7. Open **Driving Assists** and select Free (driver choice), Off or On; set stability and damage using the launcher scale.
8. For LAN sessions tick Local server; the manager adds `-no_lobby`.
9. Tick **Export session results as JSON** if you want session results saved.

The live log stays at its configured path. Before each start, the previous log is archived under `servers\server_X\log_history` so its history is retained even if Kunos truncates the file.

To register a new mod, copy its KSPKG package into the Engine account's mods folder displayed in Settings. Stop the server, select the package and press Import installed mod. Select the registered cars, then save. Supported packages no longer require manual changes to `cars.json`.

## 1. What you need

Before starting, make sure you have:

- Windows 10 or Windows 11.
- Steam installed.
- **Assetto Corsa EVO Dedicated Server** installed through Steam.
- Both manager files in the same permanent folder:
  - `EVO Web Server Manager Control Panel.exe`
  - `EVO Web Server Manager Engine.exe`

Do not use a temporary folder. Do not move or rename the folder after installing Windows Service mode.

## 2. Updating an older version

1. Stop the game servers from the web interface.
2. Open the old Control Panel and press **Stop Engine**.
3. Run the new version installer.
4. Select the old installation folder.
5. Confirm the update.

The installer preserves application settings, created servers, configurations, results and logs.

### Restart after upgrading to 1.6.1 — required sequence

After installation, follow these steps in order:

1. Open only **EVO Web Server Manager Control Panel.exe**.
2. Confirm that you want to keep existing settings. If you chose a new folder, complete the import from the previous installation first.
3. Check your startup mode. If you previously used Windows Service mode, keep **Run Engine as a Windows service before user sign-in** enabled. In the same folder the service remains registered; in a new folder it must be installed again from Control Panel after removing the old service.
4. Press **Save Settings**.
5. Press **Start / Restart Engine**.
6. Approve the Windows administrator prompt if displayed. Wait until the Engine or service status shows that it is running.
7. Press **Open Web Interface** and log in to the Dashboard.
8. Update **Assetto Corsa EVO Dedicated Server** through Steam if necessary. Make sure all game servers are stopped.
9. On the Dashboard, press **Sync Dedicated Server Files**. Wait for completion and check that each server was synchronized; running servers are skipped.
10. Press **Start** on the desired servers and verify that they remain **RUNNING**. Keep **Restore previously running servers on startup** enabled if you want automatic recovery on future starts.

**IMPORTANT: do not launch EVO Web Server Manager Engine.exe manually.** Control Panel starts the Engine in the correct mode. You may close Control Panel once the Engine is running: the web interface and game servers will remain active. No Windows reboot is required.

## 3. First start

1. Open `EVO Web Server Manager Control Panel.exe`.
2. Fill in the following fields.

### Login password

Set the password used to enter the web interface. Use a strong password, especially when the page is available from the Internet.

### EVO Dedicated Server folder

Press **Browse** and select the Steam folder containing the Assetto Corsa EVO Dedicated Server executable. It normally looks like:

`C:\Program Files (x86)\Steam\steamapps\common\Assetto Corsa EVO Dedicated Server`

### Base path

- Leave this field **empty** for normal public-IP-and-port access.
- Fill it in only when intentionally using a reverse proxy with a subpath.
- In that advanced case, a value such as `/evo` must begin with `/`.

### Public URL

Enter the complete Internet address. The most common setup uses your public IP address and the manager's web port, for example:

`http://93.45.123.10:5000`

Replace `93.45.123.10` with your real public IP. Leave the field empty if the manager is only used locally. If your public IP changes, you may use a Dynamic DNS address such as `http://myserver.ddns.net:5000`.

## 4. Control Panel checkboxes

### Disable web authentication

Keep this disabled. Enabling it removes password protection. Use it only behind another authentication system or on a trusted private network.

### Restore previously running servers on startup

Enable this to restart the game servers that were running before the Engine stopped. This option is required when you want both the web interface and game servers restored after Windows restarts.

### Enable server watchdog

Enable this to monitor running servers. After an unexpected crash, the watchdog makes no more than two restart attempts inside the configured time window. A server stopped intentionally should not be restarted.

### Start Engine with Windows after user sign-in

Use this when somebody signs in to Windows. The Engine will not run while the PC is waiting at the Windows password screen.

### Run Engine as a Windows service before user sign-in

This is the recommended mode for an unattended server PC.

1. Enable the checkbox.
2. Press **Save Settings**.
3. Approve the Windows administrator request.
4. Press **Start / Restart Engine**.

Choose only one automatic startup mode.

## 5. Save and start

1. Press **Save Settings**.
2. Press **Start / Restart Engine**.
3. Wait a few seconds.
4. Press **Open Web Interface**.

The normal local address is `http://127.0.0.1:5000`. With `/evo` as Base path, use `http://127.0.0.1:5000/evo`.

Closing the Control Panel does not stop the Engine, website or game servers.

## 6. Create your first server

1. Open the web interface and log in.
2. Press **Add Server**.
3. Open the new server's **Settings**.
4. Set the server name, TCP port, UDP port, HTTP port, maximum players, event, track, cars, session duration and weather.
5. Press **Save Settings**.
6. Return to the Dashboard.
7. Press **Start**.

## 7. Ports: the most important rule

Every server must use ports that are not used by another server or program.

| Server | TCP | UDP | HTTP |
|---|---:|---:|---:|
| Server 1 | 9700 | 9700 | 8080 |
| Server 2 | 9701 | 9701 | 8081 |
| Server 3 | 9702 | 9702 | 8082 |

TCP and UDP may use the same number on one server because they are different protocols. Two game servers must not use the same port set.

For public servers, forward their TCP and UDP ports on the router to the server PC's fixed local IP address.

## 8. Important server settings

### Dedicated log file path

Keep the default unique path:

`servers\server_X\serverConfig\Assetto Corsa EVO Server.txt`

Logs are needed for crash diagnosis and external tracking applications.

### Additional dedicated server arguments

Leave this empty unless you know exactly which supported argument is required. Invalid arguments may prevent startup.

### Mandatory pit stop

Use this only with a compatible timed race. Unsupported combinations may make the Kunos server exit immediately.

## 9. Clone an existing server

Use the clone/copy button on the source server. Track, cars, weather, race and sessions are copied. The new server receives its own identity, ports, log path and runtime state. Always check the ports before starting it.

## 10. Dashboard buttons

- **Open**: opens the server page.
- **Settings**: edits its configuration.
- **Start / Stop**: starts or stops one server.
- **Command**: displays or copies the generated command.
- **Start All Servers / Stop All Servers**: controls every server.
- **Sync Dedicated Server Files**: updates the required managed-server files from the configured Kunos folder.

## 11. Internet access

The manager normally listens on TCP web port 5000. The simplest setup is direct public-IP-and-port access.

1. Give the server PC a fixed local IP address, for example `192.168.1.50`.
2. Open the router settings.
3. Create a Port Forwarding or Virtual Server rule.
4. Select the **TCP** protocol.
5. Set both external and internal ports to `5000`.
6. Select the server PC or enter its fixed local IP address.
7. Save the rule.
8. Leave **Base path empty** in Control Panel.
9. Set **Public URL** to `http://YOUR_PUBLIC_IP:5000`.
10. Test the address from a phone with Wi-Fi disabled.

The configured application port, forwarded router port and port in the public address must match.

> Direct `http://IP:port` access does not encrypt passwords or traffic. Use a strong, unique password. HTTPS through a reverse proxy can be added later for better security.

### Advanced alternative: domain, HTTPS and Caddy

Caddy is optional. Use it only when you want a domain, HTTPS or a public subpath. For a `/evo` public subpath, set Base path to `/evo` and Public URL to the complete HTTPS address. Always keep web authentication enabled on public installations.

## 12. Create and start a server with modded cars

This procedure applies to `.kspkg` car mods supported by recent Assetto Corsa EVO Dedicated Server versions.

### Step 1 - Stop the server you want to edit

1. Open the EVO Web Server Manager Dashboard.
2. Find the required server.
3. Press **Stop** if it is running.
4. Wait until its status is **STOPPED**.

Never add or replace a mod while the server is running.

### Step 2 - Copy the mod to the server PC

For **Direct start** or **Start after Windows sign-in**:

1. Press `Win + R`.
2. Paste `%USERPROFILE%\Saved Games\ACE-Server\mods`.
3. Press Enter.
4. Create the folder if it does not exist.
5. Copy the `.kspkg` file into it.

For **Run Engine as a Windows service before user sign-in**:

1. Open File Explorer as administrator.
2. Go to `C:\Windows\System32\config\systemprofile\Saved Games\ACE-Server\mods`.
3. Create any missing folders.
4. Copy the `.kspkg` file into the folder.
5. Approve the administrator request.

If you are unsure which mode is active, keep the exact same file in both locations. Never keep two different versions of the same mod.

### Step 3 - Select the modded car in our web panel

1. Return to the Dashboard.
2. Press **Settings** on the server.
3. Find the **Cars** list.
4. Search for the modded car.
5. Select its checkbox.
6. Press **Save Settings**.

The manager must know the mod's internal mechanical preset. If the car is not shown, do not guess a name or select a similar standard car: the mod is not registered in the manager's data yet.

In that case, the real mechanical preset from the `.kspkg` must be added to `servers\server_X\cars.json` and to the server's `cars` list. This is a technical operation: use the mod-import feature when available in the installed version, or ask the project support team to add the package. An incorrect preset makes the game server exit.

### Step 4 - Start and check the server

1. Return to the Dashboard.
2. Press **Start**.
3. Wait for at least one minute.
4. Confirm that the status remains **RUNNING**.
5. Open the dedicated log configured for that server.
6. Search for the mod's technical preset name.
7. Look for `Sha unique content: ...`.
8. Also check for `Listening to TCP`, `Listening to UDP` and `Websocket status changed: CONNECTED`.

`Sha unique content` confirms that the dedicated server calculated the identifier for the custom content used by the session.

### Step 5 - Install the same mod on every driver's PC

Every driver must:

1. Close Assetto Corsa EVO.
2. Press `Win + R`.
3. Paste `%USERPROFILE%\Saved Games\ACE\mods`.
4. Create the folder if it does not exist.
5. Copy the exact same `.kspkg` file used by the server.
6. Restart the game and join the server.

The filename alone is not enough: the contents must be identical. Different versions can fail Kunos SHA verification.

### Updating an installed mod

1. Stop the server from our web panel.
2. Remove the old `.kspkg` from the server mod folders.
3. Copy the new version.
4. Give the exact same new file to every driver.
5. Check whether the preset name changed.
6. Start the server and check the log again.

### Quick mod checklist

- [ ] Server stopped before copying files.
- [ ] `.kspkg` stored in the correct folder for the selected startup mode.
- [ ] Modded car visible and selected in Settings.
- [ ] Settings saved.
- [ ] Correct preset shown in the log.
- [ ] `Sha unique content` shown in the log.
- [ ] Server still RUNNING after at least one minute.
- [ ] Every driver installed the exact same `.kspkg` file.

## 13. Final checklist

- [ ] Both executable files are in the same folder.
- [ ] The selected Kunos folder is correct.
- [ ] The web password has been changed.
- [ ] Engine status is running.
- [ ] The local web page opens.
- [ ] Every server has unique ports.
- [ ] Every server has its own log file.
- [ ] Settings were saved.
- [ ] The server remains RUNNING for at least one minute.
- [ ] Restore previously running servers is enabled when automatic full recovery is required.

## 14. Common problems

### The web page does not open

Restart the Engine, check that port 5000 is free, and test the local address before the public one.

### The website starts after reboot, but game servers do not

Enable **Restore previously running servers on startup**.

### A game server starts and then stops

Read its dedicated log, check for port conflicts, verify race and mandatory-pit-stop settings, remove unsupported extra arguments, and confirm that Kunos files are updated.

### Windows Service does not start

Do not move the application folder. Open Control Panel, press **Start / Restart Engine**, and approve the administrator request. If needed, remove Service mode, save, then enable and save it again.

### The login page keeps returning

Check browser cookies, make sure Base path and Public URL match the address actually used, clear the site's cookies, and log in again.

---

EVO Web Server Manager is not affiliated with Kunos Simulazioni.
