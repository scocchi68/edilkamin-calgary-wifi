# Stato del progetto

Aggiornato: 01/01/2027 (setup funzionante e ripulito per la pubblicazione).

## Cosa funziona

| Componente | Stato |
|---|---|
| Collegamento seriale | ESP32-S3 sulla presa **SERIALE DB9** della scheda LX-64-AIR: TTL 5 V diretto con partitore, **9600 8N1**, pin 1=RxD, 5=TxD, 6=GND (schema in [`collegamento-seriale-esp32.md`](collegamento-seriale-esp32.md)) |
| Firmware ESP32 | `firmware/rs485_probe` con API HTTP (`/api/status`, `/api/log`, `/api/clear`, `/api/send`, `/api/sendhex`), provisioning WiFi da pagina (AP di riserva `Calgary-485` / `calgary485`), OTA |
| Web UI di collegamento | `firmware/webui`: log live TX/RX, configurazione UART, invio frame, probe, OTA da `/update` |
| Protocollo | **Omnicard** decodificato e verificato sul campo: lettura/scrittura parametri `E`, EEPROM `X`, orologio `Y`, viste `M/S/C/G/I/L` (vedi [`protocollo-omnicard.md`](protocollo-omnicard.md)) |
| Mappa parametri | Pellet P1–P5/AC/AR/PW/PxL/PxH, Coclea MAX, Air, Pascal, Temp Test, Wash/Plus, Delta P, temperature, contatori (Pell. Kg CAT, Start AC, Time Go), flag e buzzer: vedi [`mappa-eeprom.md`](mappa-eeprom.md) |
| ON/OFF caldaia | Frame `@E000EWB0101!!` / `@E000EWB0100!!` (per l'ON da seriale serve `0x016A=0` = termostato esterno off) |
| Home Assistant | Poll minuto (`caldaia_poll.py`), sensori `sensor.calgary_*`, `switch.caldaia_seriale` (OFF manuale = forzatura `input_boolean.caldaia_forzatura_off`), pulsante **Forza spegnimento** `switch.forza_spegnimento` (dashboard HA PC + pagina tablet `/local/caldaia/index.html?embed=1`), `sensor.stato_caldaia` dallo stato reale della scheda (`flag_on`; automazione `caldaia_sync_stato_reale` allinea lo switch se accesa/spenta localmente), automazione cronotermostati con anti-ciclo (min_on 15 min, min_off 15 min = post-ventilazione), **grazia di spegnimento 90 s** (guardia Tm 66 °C = set+2, stop immediato) e **warmup dinamico** (`caldaia_warmup.py`: WARMUP TIME 4 min se Tm ≥ 55 °C, altrimenti 10 min), log solo con flag `input_boolean.log_caldaia` |
| Scrittura parametri | Solo con flag `input_boolean.caldaia_modifica_abilitata` ON (default OFF): limiti di sicurezza (`LIM`), little-endian, backup, log JSON, ACK + verifica di rilettura, rigenerazione tabella |
| Modalità di lavoro | `0x0016` (`flag_16` / `sensor.calgary_modo`): `0` = **Modula Potenze** (set acqua 64–68 °C, consigliata con ON/OFF seriale/HA), `1` = **ClimaComfort** (set ambiente dal radiocomando; senza sonda ambiente `Air --°C` la scheda resta in P1 → termosifoni tiepidi). Cambio via `caldaia_modo.py` / `script.caldaia_modula_potenze` / `script.caldaia_clima_comfort` |
| Setpoint acqua | `0x001D` (u16 ×10 °C, letto dal polling in `sensor.calgary_set`); tabella soglie potenze `0x0191..0x019A` = `[Set, Set−2, Set−4, Set−6, Set−8]`; per avere ~64 °C reali con entrambe le zone aperte serve Set 67–68 °C (droop 2–3 °C). Scrittura via `caldaia_set_acqua.py` / `script.caldaia_imposta_acqua` |
| Dashboard Home Assistant | Dashboard `Caldaia` (`caldaia-dashboard`): vista *Panoramica* (mushroom cards) e vista *Parametri* (card JS `caldaia-param-table.js`, click sul numero → modifica) |
| Dashboard NAS/Linux | `nas/site/index.html`: **spaccato animato** della caldaia + storico + cronotermostati + dati scheda; scheda *Parametri* con flag di scrittura e modifica inline; snapshot ogni minuto via cron |
| Pagina tablet in HA | `/local/caldaia/index.html?embed=1` (sorgente `ha/www/caldaia/`): spaccato + Cronotermostati ECHO BUS + Storico mandata, senza *Dati dalla scheda* né Parametri; incorporata come nuova pagina **Caldaia** nel pannello tablet `/local/panel/pannello.html`; snapshot ogni minuto con `caldaia_tablet_snap.py` |

## Cosa resta aperto / possibili sviluppi

- **Parametri/flag non ancora identificati**: 0x0136, 0x014F, 0x0158–0x015F, 0x0166–0x0167, parte dei runtime 0x0170–0x019A e pagine C1/C2/T.BOARD/Cor/Err del pannello.
- **Flash firmware scheda**: il codice ATmega64 non è leggibile via seriale (lock bit attivi); bootloader XMODEM solo in scrittura. Non è necessario per il progetto.
- **Consumi**: misura del consumo pellet reale nel tempo (contatore `0x00E6` e stima da potenza); misura dedicata quando il cronotermostato taverna chiama.
- **Ottimizzazione pellet**: i parametri di combustione sono già "risicati" (P1 ~1.3–1.5 kg/h vs 1.7 kg/h di targa; fumi P1 165–170 °C > TempTest1 110 °C → Leonardo su P1L 15%): non toccare pellet/aria/Pascal senza analizzatore fumi. Le leve sicure sono in [`ridurre-consumi.md`](ridurre-consumi.md) (mandata 68→62–64 °C, crono a fasce, pulizia, pellet asciutto, al massimo Delta P 2.0→3.0 °C).

## Note e sicurezza

- Modificare parametri EEPROM può influire su combustione e sicurezza: usare sempre il flag di modifica, backup e verifica; non bypassare mai termocoppia, pressostato o termostati di sicurezza.
- La presa SERIALE è TTL 5 V: **non** collegare VCC della caldaia all'ESP32 e non toccare la scheda con caldaia alimentata (230 V non isolati).
- La dashboard NAS non ha login: solo rete locale o reverse proxy con autenticazione.
- Il repository non include software proprietario Edilkamin/LINX né il video originale del pannello (vedi `docs/video-2026-12-28/` per i fotogrammi).

## Cronologia sintetica

- 28/12/2026: identificazione scheda LX-64-AIR/LX64 WRS; letture iniziali dal pannello.
- 29–30/12/2026: scoperta del protocollo Omnicard sulla seriale TTL; primo collegamento ESP32-S3; dump EEPROM e RAM.
- 30–31/12/2026: mappatura pellet, wash/plus; integrazione Home Assistant (poll, ON/OFF, crono ECHO BUS, dashboard, scrittura protetta); primo dump `X` (EEPROM 2 KB) e log.
- 31/12/2026: decifrazione parametri e flag con log in diretta; analisi consumi.
- 01/01/2027: dashboard NAS con spaccato animato realistico (fiamma, acqua, fumi, velocità P1–P5, radiatore), storico, flag di scrittura da pagina; **warmup dinamico e grazia di spegnimento** per ridurre lo spreco di pellet sulle accensioni a caldo; pulizia e preparazione del repository pubblico.
