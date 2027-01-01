# Edilkamin Calgary 24 kW → controllo e monitoraggio via seriale (ESP32-S3 + Home Assistant + dashboard)

Progetto **non ufficiale** per leggere e comandare una caldaia a pellet **Edilkamin Calgary 24 kW** (scheda **LINX LX-64-AIR**, `LX64 WRS` / `R1118800`, ATmega64) attraverso la sua presa **SERIALE DB9** (TTL 5 V, 9600 8N1), con:

- **ESP32-S3** collegato alla seriale: firmware con API HTTP + **web UI di collegamento** (log live TX/RX, configurazione UART, invio frame, probe)
- **Protocollo Omnicard** documentato: lettura/scrittura di parametri EEPROM, memoria `X`, orologio `Y`, RAM
- **Home Assistant**: sensori (`sensor.calgary_*`), comando ON/OFF, automazione dai cronotermostati con anti-ciclo, scrittura parametri in sicurezza (flag + backup + log + rilettura), dashboard **Caldaia** con tabella parametri editabile
- **Dashboard indipendente su NAS/Linux**: **spaccato animato della caldaia** (fiamma, acqua, fumi, coclea, ventole, radiatore) con tutti i valori, storico e parametri, senza Home Assistant sul client

> ⚠️ **Attenzione**: sulla scheda c'è tensione di rete 230 V. Tutte le modifiche sono a proprio rischio; la garanzia può decadere. Non scollegare mai termocoppia, pressostato o termostati di sicurezza. Questo progetto **non è affiliato** con Edilkamin o LINX e non contiene firmware o software proprietari.

## ⚠️ Esclusione di responsabilità (liability disclaimer)

Questo repository è fornito **"così com'è" (AS IS), senza alcuna garanzia**, espressa o implicita (vedi [`LICENSE`](LICENSE), licenza MIT).

**L'uso del codice, della documentazione, degli schemi, dei comandi e delle procedure è completamente a carico e sotto la responsabilità esclusiva di chi lo utilizza.** L'autore e i contributori **non si assumono alcuna responsabilità** per **danni a cose o a persone**, incendi, perdite, malfunzionamenti, invalidazione della garanzia, costi o conseguenze di qualsiasi natura derivanti dall'uso, dal cattivo uso o dall'abuso di questo repository — inclusi, a titolo di esempio: la scrittura di parametri EEPROM o di combustione, gli interventi su impianti elettrici e idraulici, la manipolazione di tensioni di rete 230 V, il comando a distanza della caldaia o l'uso di informazioni non verificate.

- Lavorare sulla scheda solo con la caldaia **scollegata dalla rete elettrica**; per il solo collegamento seriale rispettare l'isolamento (USB isolata o PC a batteria).
- Le modifiche ai parametri di combustione (pellet, aria, Pascal, Temp Test, ecc.) vanno effettuate **solo da personale qualificato e con analizzatore fumi**: valori errati possono essere pericolosi.
- Rispettare il manuale del costruttore, le norme vigenti e la garanzia: ogni intervento non autorizzato può invalidarla.
- Chi utilizza questo progetto si assume **ogni rischio e responsabilità** per la sicurezza propria, di terzi e dei beni.

*This project is provided "as is" without warranty of any kind. The user is solely responsible for any use of this repository; the author and contributors accept no liability for any damage to property or persons, fire, loss, injury, warranty voiding or other consequences.*

## Come funziona

```
                         USB 5V            DB9 SERIALE (TTL 5V, 9600 8N1)
 [Caldaia Calgary]  ── pin 5 TxD ──[R1 1k + R2 2k]──► GPIO18 ESP32-S3
   scheda LX-64     ◄─ pin 1 RxD ◄──[R3 1k]────────── GPIO17 ESP32-S3
   ATmega64            pin 6 GND ──────────────────── GND
                                                      │ WiFi
                         ┌────────────────────────────┴───────────────────────────┐
                         │  ESP32-S3 (firmware rs485_probe) /api/status,log,send   │
                         └───────────┬───────────────────────────────┬────────────┘
                                     │ HTTP                          │ HTTP (browser)
                         ┌───────────┴───────────┐         ┌─────────┴──────────┐
                         │ Home Assistant        │         │ Web UI di bordo    │
                         │ - sensori calgary_*   │         │ (firmware webui)   │
                         │ - switch ON/OFF       │         │ log live, config,  │
                         │ - automazioni crono   │         │ invio frame        │
                         │ - dashboard Caldaia   │         └────────────────────┘
                         └───────────┬───────────┘
                                     │ API REST (token)
                         ┌───────────┴───────────┐
                         │ Dashboard NAS/Linux   │  ← spaccato animato + parametri
                         │ (cron 1 min → JSON)   │
                         └───────────────────────┘
```

### Cablaggio seriale (riassunto)

- Pin scheda: **1 = RxD**, **5 = TxD**, **6 = GND**; 9600 8N1, ASCII. **Non** è RS-485 e non serve alcun convertitore.
- Livello **TTL 5 V**: GPIO18 dell'ESP32 **non è 5 V tolerant** → partitore **R1 1 kΩ in serie + R2 2 kΩ verso GND** (5 V → 3,3 V). GPIO17 (3,3 V) basta per il VIH dell'ATmega64 (3,0 V); R3 1 kΩ opzionale.
- **Non collegare VCC** della caldaia all'ESP32 (si alimenta via USB). Solo GND, TX, RX.
- Massa scheda a 230 V non isolata: usare PC a batteria o USB isolata; verificare ~0 V tra GND caldaia e GND USB prima di collegare.
- Il connettore a 4 fili è il bus **Domoklima** (non usarlo). Dettagli e schema: [`docs/collegamento-seriale-esp32.md`](docs/collegamento-seriale-esp32.md), [`docs/schema-esp32-seriale-ttl.png`](docs/schema-esp32-seriale-ttl.png).

## Contenuto del repository

```
edilkamin-calgary-wifi/
├── firmware/
│   ├── rs485_probe/      firmware ESP32-S3 in uso: API HTTP per frames (9600 8N1)
│   ├── webui/            interfaccia web di collegamento (log live, UART, invio frame, OTA)
│   ├── dashboard/        dashboard dimostrativa con simulatore (prototipo)
│   ├── autobaud/         misura baud rate reale sulla linea
│   ├── sniffer/          dump esadecimale dei frame (analisi)
│   ├── rs485_scanner/    scanner Modbus (ricerca storica)
│   └── tx_test/          test del percorso TX verso il transceiver
├── ha/                   integrazione Home Assistant
│   ├── scripts/          caldaia_poll.py, caldaia_write_param.py, caldaia_regen_params.py, ...
│   ├── www/              caldaia-param-table.js (custom card parametri editabile)
│   ├── dashboard/        caldaia-dashboard.yaml (config raw della dashboard "Caldaia")
│   └── config/           snippet YAML: configuration, automations, esempio cronotermostati ECHO BUS
├── nas/                  dashboard indipendente su NAS/Linux
│   ├── build_dashboard.py  genera site/index.html (spaccato SVG animato + parametri)
│   ├── site/index.html     pagina pronta
│   ├── caldaia-snap.sh     cron 1 min: sensori HA → data.json + storico.csv
│   ├── cgi-bin/            caldaia_set.sh (scrittura), caldaia_flag.sh (flag modifica)
│   ├── deploy_nas.py       deploy SSH (paramiko) + cron
│   └── portal-card.html    card di esempio per un portale locale
├── tools/                script Python per PC: link al protocollo, dump, monitor live
├── esphome/              esempi ESPHome (sniffer UART iniziale; non usati dal setup finale)
├── docs/                 protocollo, mappa EEPROM, parametri, consumi, sicurezza, dump
└── README.md
```

## Immagini dei risultati

**Dashboard sul NAS — spaccato animato della caldaia (dati reali, caldaia accesa in P1)**
![Dashboard Caldaia sul NAS con spaccato animato](docs/img/dashboard-nas.png)

**Pagina tablet in Home Assistant (`/local/caldaia/index.html?embed=1`) — spaccato + Cronotermostati ECHO BUS + Storico mandata**
![Pagina tablet Caldaia in Home Assistant](docs/img/dashboard-tablet.png)

**Scheda Parametri — tabella EEPROM con flag di scrittura e modifica inline**
![Scheda Parametri EEPROM](docs/img/parametri.png)

## Firmware ESP32-S3

| Firmware | Funzione |
|---|---|
| `firmware/rs485_probe` | **In uso**: legge/scive frame sullla UART1 (9600 8N1, TX=GPIO17, RX=GPIO18) ed espone `/api/status`, `/api/log`, `/api/clear`, `/api/send?t=...`, `/api/sendhex?h=...`; config WiFi da pagina, OTA. |
| `firmware/webui` | **Interfaccia di collegamento** completa: pagina web con log live TX/RX colorato, configurazione UART (baud/parità/stop), invio frame, probe ripetuto, aggiornamento OTA da `/update`. AP di riserva `Calgary-485` / `calgary485` su `192.168.4.1`. |
| `firmware/dashboard` | Prototipo di dashboard con simulatore (grafici; senza seriale reale). |
| `firmware/autobaud`, `sniffer` | Strumenti di scoperta del protocollo (monitor seriale USB). |
| `firmware/rs485_scanner`, `tx_test` | Ricerca storica Modbus e test TX. |

Compilazione con Arduino IDE: scheda **ESP32S3 Dev Module**, USB CDC On Boot = Enabled. Il WiFi si configura dalla pagina web; i default `Calgary-485` / `calgary485` e l'OTA (`calgary`) vanno cambiati per l'uso reale.

## Firmware compilati (release v1.0.0)

Nella release https://github.com/scocchi68/edilkamin-calgary-wifi/releases/tag/v1.0.0 sono allegati i firmware **già compilati** (ESP32-S3, `arduino-cli` 1.5.1, core `esp32` 4.0.0, partizione 4 MB di default):

| Firmware | File release (`*_app.bin` / `*_merged.bin`) | Uso |
|---|---|---|
| `rs485_probe` | `calgary_rs485_probe_s3_app.bin` / `_merged.bin` | firmware API seriale (9600 8N1, TX=GPIO17, RX=GPIO18) — usato da HA e dashboard |
| `webui` | `calgary_webui_s3_app.bin` / `_merged.bin` | interfaccia web di collegamento (log live, configurazione UART, invio frame, OTA) |
| `dashboard` | `calgary_dashboard_s3_app.bin` / `_merged.bin` | dashboard dimostrativa con simulatore |
| `rs485_scanner` | `calgary_rs485_scanner_s3_app.bin` / `_merged.bin` | scanner Modbus (ricerca storica) |
| `autobaud` | `calgary_autobaud_s3_app.bin` / `_merged.bin` | misura del baud rate |
| `sniffer` | `calgary_sniffer_s3_app.bin` / `_merged.bin` | sniffer UART (analisi) |
| `tx_test` | `calgary_tx_test_s3_app.bin` / `_merged.bin` | test TX |
| checksum | `SHA256SUMS-edilkamin-calgary-wifi-v1.0.0.txt` | SHA-256 di tutti i file |

- `*_app.bin`: aggiornamento via web/OTA (o `esptool.py --chip esp32s3 write_flash 0x10000 ..._app.bin` con bootloader già presente).
- `*_merged.bin`: immagine completa per scheda vergine: `esptool.py --chip esp32s3 write_flash 0x0 calgary_*_s3_merged.bin`.

## Protocollo e mappa parametri

- Protocollo **Omnicard** (9600 8N1, ASCII): lettura `@<tipo><addr4>RB<len2>!!\r` → risposta `@<tipo>W B<len2><dati><stato2>\r` (`00` = OK); scrittura `@<tipo><addr4>WB<len><dati>!!\r` → ACK. Tipi: `E` parametri/EEPROM, `X` EEPROM 2 KB, `Y` orologio, `M`/`S`/`C`/`G`/`I`/`L` viste aggiuntive. Dettagli: [`docs/protocollo-omnicard.md`](docs/protocollo-omnicard.md).
- ON/OFF caldaia: `@E000EWB0101!!` / `@E000EWB0100!!`. Per l'accensione da seriale serve `0x016A = 0` (termostato esterno disattivo).
- Mappa EEPROM/parametri decifrati (pellet, aria, Pascal, Temp Test, wash/plus, temperature, contatori, flag): [`docs/mappa-eeprom.md`](docs/mappa-eeprom.md) e [`docs/parametri-calgary.md`](docs/parametri-calgary.md).
- Dump binari di esempio: [`docs/dump/`](docs/dump/).

## Home Assistant

Tutto in [`ha/`](ha/) con guida [`ha/README.md`](ha/README.md). In breve:

- **Sensori**: `caldaia_poll.py` (cron ogni minuto se `input_boolean.log_caldaia` è ON) legge la scheda, pubblica `sensor.calgary_*` (solo su variazione) e calcola il consumo reale; se manca `sensor.caldaia_parametri` rigenera i parametri.
- **Comando ON/OFF**: `switch.caldaia_seriale` → `rest_command` verso l'ESP32 con i frame Omnicard.
- **Automazione cronotermostati**: se almeno uno dei 3 cronotermostati (giorno/notte/taverna, via ECHO BUS) è attivo → ON; OFF solo quando sono tutti spenti; anti-ciclo `min_on` 15 min / `min_off` 20 min.
- **Parametri EEPROM**: tabella nella vista *Parametri* della dashboard `Caldaia` (`caldaia-param-table.js`), modifica inline solo con flag `input_boolean.caldaia_modifica_abilitata` ON (default OFF), limiti di sicurezza per ogni parametro, backup, log, verifica di rilettura e rigenerazione tabella. Tutto in [`docs/lettura-e-scrittura.md`](docs/lettura-e-scrittura.md).

## Dashboard indipendente (NAS / Linux) — spaccato animato

In [`nas/`](nas/) con guida [`nas/README.md`](nas/README.md):

- **Spaccato SVG** della caldaia: serbatoio pellet con livello reale, coclea con vite animata, braciere con letto di braci, fiamma multistrato con turbolenza (filtro SVG), camera di combustione, scambiatore, aspiratore fumi, ventola aria, pompa con motore, impianto casa con radiatore.
- **Flusso acqua**: tratteggio animato colorato dalla temperatura e **velocità in base alla potenza P1…P5** (P1 lenta → P5 veloce); nel radiatore il colore cambia lungo il passaggio (mandata → ritorno).
- **Fumi e aria**: velocità/stato in base a potenza; fiamma assente e tutto fermo a caldaia spenta.
- **Pulsante ▶ Anteprima**: simula P1 (senza toccare la caldaia reale) per vedere le animazioni.
- **Scheda Parametri** separata: tabella completa con modifica inline (flag ON/OFF direttamente dalla pagina, con conferma; la scrittura passa da HA e mantiene backup/log/verifica).
- **Storico** mandata/set in `storico.csv` + grafico; snapshot `data.json` aggiornato ogni minuto dal NAS via cron.
- **Versione tablet in HA** (`/local/caldaia/index.html?embed=1`, sorgente in `ha/www/caldaia/`): solo spaccato caldaia + cronotermostati ECHO BUS + storico mandata, senza *Dati dalla scheda* né tab Parametri, incorporabile nel pannello tablet.
- Card di esempio per un portale locale in `nas/portal-card.html`.

## Strumenti per PC (`tools/`)

- `calgary_link.py` — libreria/CLI per leggere, scrivere, fare dump via API dell'ESP32 (env `CALDAIA_ESP`).
- `live_monitor.py` + `live_monitor.html` — monitor live con proxy locale (evita CORS).
- `dump_e.py`, `capture_caldo.py`, `stato_caldaia.py` — dump EEPROM e stato.
- `omnicard_probe.py`, `rs485_scan.py` — probe seriale diretto (pyserial) e scanner Modbus storico.
- `decode_rwms.py` — decodifica log dello sniffer.

## Documentazione

| Documento | Contenuto |
|---|---|
| [`docs/STATO.md`](docs/STATO.md) | Stato attuale, cosa funziona, cosa resta aperto |
| [`docs/collegamento-seriale-esp32.md`](docs/collegamento-seriale-esp32.md) | Schema elettrico e collegamento seriale TTL |
| [`docs/protocollo-omnicard.md`](docs/protocollo-omnicard.md) | Protocollo, frame, tipi di memoria, CRC |
| [`docs/mappa-eeprom.md`](docs/mappa-eeprom.md) | Mappa EEPROM/RAM e parametri decifrati |
| [`docs/elenco-parametri-omnicard.txt`](docs/elenco-parametri-omnicard.txt) | Elenco completo dei 105 parametri con valori attuali, spiegazioni e comandi ASCII di lettura/scrittura |
| [`docs/parametri-calgary.md`](docs/parametri-calgary.md) | Menu service, parametri, letture dal pannello |
| [`docs/lettura-e-scrittura.md`](docs/lettura-e-scrittura.md) | Come scrivere in sicurezza (backup, limiti, verifica) |
| [`docs/ridurre-consumi.md`](docs/ridurre-consumi.md) | Metodo e numeri per il consumo pellet |
| [`docs/analisi-e-parametri.md`](docs/analisi-e-parametri.md) | KPI, rendimento, strumentazione |
| [`docs/manuale-ufficiale.md`](docs/manuale-ufficiale.md) | Estratti del manuale Calgary/Orlando |
| [`docs/forum-trovati.md`](docs/forum-trovati.md) | Fonti e informazioni dai forum |
| [`docs/video-pannello-2026-12-28.md`](docs/video-pannello-2026-12-28.md) | Schermate del pannello frontale (fotogrammi in `docs/video-2026-12-28/`) |

## Sicurezza e limiti

- **230 V** sulla scheda: lavorare sempre con caldaia scollegata dalla rete per modifiche hardware; per il solo collegamento seriale rispettare l'isolamento (USB isolata/batteria).
- **Parametri combustione** (pellet, aria, Pascal): non modificarli senza analizzatore fumi; valori sbagliati possono danneggiare la caldaia o essere pericolosi. Le leve sicure di risparmio sono descritte in [`docs/ridurre-consumi.md`](docs/ridurre-consumi.md).
- Il flag di modifica è **OFF di default**; ogni scrittura controlla range, fa backup, log e rilettura.
- La dashboard NAS non ha login: esporla solo sulla rete locale (o protetta da reverse proxy con autenticazione).
- Il codice del firmware della scheda (ATmega64) **non è leggibile** via seriale (lock bit attivi); il progetto non distribuisce firmware Edilkamin.

## Ringraziamenti e licenza

- **Un ringraziamento particolare a Dr. ToM (Torsten)** per il prezioso aiuto e le informazioni condivise: conferma del pinout della presa SERIALE (pin 1 = RxD, 5 = TxD, 6 = GND), comandi di esempio verificati sulla sua LX-64-HYDRO e supporto nella comprensione del protocollo Omnicard.
- Informazioni e verifiche sul campo condivise dalla community di stufapellet.forumcommunity.net e manualistica Edilkamin.
- Codice del progetto: licenza **MIT** (vedi [`LICENSE`](LICENSE)). Marchi e nomi citati appartengono ai rispettivi proprietari.
