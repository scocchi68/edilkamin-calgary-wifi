# Integrazione Home Assistant

Questa cartella contiene tutto il necessario lato Home Assistant per la caldaia Edilkamin Calgary via ESP32-S3 (`firmware/rs485_probe`).

## Contenuto

| File | Cosa fa |
|---|---|
| `scripts/caldaia_poll.py` | Legge la caldaia via ESP32 e aggiorna i sensori `sensor.calgary_*` (solo su variazione) e il consumo reale; se manca `sensor.caldaia_parametri` rigenera i parametri |
| `scripts/caldaia_write_param.py` | Scrive UN parametro EEPROM (u8/u16 little-endian) solo se il flag `input_boolean.caldaia_modifica_abilitata` è ON; limiti di sicurezza (`LIM`), backup, log, verifica di rilettura |
| `scripts/caldaia_param_read.py` | Legge il valore attuale del parametro scelto in `input_select.caldaia_parametro` e lo precompila in `input_number.caldaia_valore_parametro` |
| `scripts/caldaia_regen_params.py` | Rilegge tutti i parametri, aggiorna `sensor.caldaia_parametri` (attributo `vals`), il markdown della dashboard (se presente), CSV/JSON e il file `/config/www/caldaia_parametri.csv` |
| `scripts/caldaia_sync_clock.py` | Sincronizza l'orologio della scheda (`@Y0000WB07...`) |
| `scripts/ha_ws.py` | Client WebSocket minimale (stdlib) usato da `caldaia_regen_params.py` per aggiornare la dashboard |
| `www/caldaia-param-table.js` | Custom card Lovelace (modulo JS) con la tabella parametri editabile (colori hex↔decimale, click sul numero → modifica) |
| `www/caldaia/index.html` | Pagina spaccato per tablet, ospitata da HA su `/local/caldaia/`; con `?embed=1` mostra solo spaccato + cronotermostati ECHO BUS + storico mandata (niente header, tab Parametri e *Dati dalla scheda*) |
| `scripts/caldaia_tablet_snap.py` | Ogni minuto aggiorna `/config/www/caldaia/data.json` e `storico.csv` per la pagina tablet (stessi dati della dashboard NAS) |
| `scripts/caldaia_warmup.py` | **Warmup dinamico**: prima dell'accensione legge `Tm` (0x021E) e imposta `WARMUP TIME` (0x0154) a 4 min se `Tm ≥ 55 °C` (altrimenti 10 min); dopo lo spegnimento ripristina 10 min; verifica in rilettura, fail-safe, log e sensore `sensor.caldaia_warmup` |
| `scripts/caldaia_modo.py` | **Modalità di lavoro** (`0x0016`): `modula` = 0 / **MODULA POTENZE** (set acqua, consigliata con ON/OFF seriale), `comfort` = 1 / **CLIMA COMFORT** (set ambiente dal radiocomando; senza sonda ambiente resta in P1), `status`; verifica in rilettura, log e sensore `sensor.caldaia_modo`. Richiamabile dagli script HA `caldaia_modula_potenze` / `caldaia_clima_comfort` |
| `scripts/caldaia_set_acqua.py` | **Setpoint acqua** (`0x001D`, u16 ×10, 30–80 °C): `status` o valore in °C; verifica in rilettura, log; richiamabile dallo script HA `caldaia_imposta_acqua` (campo `gradi`). Il polling legge il set da `0x001D` |
| `dashboard/caldaia-dashboard.yaml` | Configurazione raw della dashboard **Caldaia** (viste *Panoramica* e *Parametri*) |
| `config/caldaia-configuration.yaml` | Snippet `configuration.yaml`: input_boolean/select/number, template sensor/switch, rest_command, shell_command, script |
| `config/caldaia-automations.yaml` | Automazioni: log periodico, precompila parametro, cronotermostati ECHO BUS con anti-ciclo (min_on 15 min, min_off 15 min), grazia di spegnimento (90 s, guardia Tm 66 °C) e warmup dinamico; reset di WARMUP TIME a 10 dopo lo spegnimento |
| `config/echobus-cronotermostati.yaml` | Esempio (da adattare) per esporre i 3 cronotermostati ECHO BUS come `binary_sensor.cronotermostato_*` |

## Installazione

1. **Token Home Assistant** (Profilo → Sicurezza → Token di accesso long-lived) e salvalo in `/config/.caldaia_token` (permessi `600`):
   ```bash
   printf '%s' 'IL_TUO_TOKEN' > /config/.caldaia_token && chmod 600 /config/.caldaia_token
   ```
   In alternativa i variabili d'ambiente `HA_TOKEN` / `HA_TOKEN_FILE`. Gli script usano di default `HA_URL=http://127.0.0.1:8123` (funziona sul host HA) e `CALDAIA_ESP_URL=http://192.168.1.146`.
2. Copia gli script:
   ```bash
   cp ha/scripts/*.py /config/scripts/
   cp ha/www/caldaia-param-table.js /config/www/
   ```
3. Unisci i blocchi di `ha/config/caldaia-configuration.yaml` in `configuration.yaml` (o in un package) sostituendo `<ESP32_IP>` con l'IP dell'ESP32-S3. Aggiungi `ha/config/caldaia-automations.yaml` in `automations.yaml` e, se usi i cronotermostati ECHO BUS, adatta `ha/config/echobus-cronotermostati.yaml`.
4. Riavvia Home Assistant (o ricarica configurazione e automazioni).
5. **Dashboard Caldaia**:
   - Impostazioni → Dashboard → Aggiungi dashboard: titolo `Caldaia`, URL `caldaia-dashboard`, icona `mdi:fire`
   - Apri la dashboard → modifica → editor configurazione raw → incolla il contenuto di `ha/dashboard/caldaia-dashboard.yaml`
   - Impostazioni → Dashboard → Risorse → Aggiungi risorsa: URL `/local/caldaia-param-table.js?v=1`, tipo **JavaScript module** (la vista Panoramica usa le card `custom:mushroom-*`: installa [Mushroom Cards](https://github.com/piitaya/lovelace-mushroom) tramite HACS; la vista Parametri usa `custom:caldaia-param-table`)
6. Attiva `input_boolean.log_caldaia` per abilitare il polling ogni minuto. Per un primo popolamento dei parametri: Impostazioni → Strumenti per sviluppatori → Azioni → `shell_command.caldaia_param_read` (o esegui `caldaia_regen_params.py`).

## Pagina per tablet (`/local/caldaia/index.html?embed=1`)

La stessa pagina spaccato della dashboard NAS può essere servita direttamente da Home Assistant (stessa origine → funziona anche in HTTPS e dentro iframe del pannello tablet):

1. Copia `ha/www/caldaia/index.html` in `/config/www/caldaia/index.html` (oppure rigenerala con `python nas/build_dashboard.py` e copia `nas/site/index.html`).
2. Copia `ha/scripts/caldaia_tablet_snap.py` in `/config/scripts/` e aggiungi `shell_command.caldaia_tablet_snap` + l'automazione `caldaia_tablet_snap` (presenti in `ha/config/`). Ogni minuto lo script scrive `/config/www/caldaia/data.json` e `storico.csv` usando il token in `/config/.caldaia_token`.
3. Apri `http://<HA>:8123/local/caldaia/index.html?embed=1`: in modalità *embed* restano visibili **spaccato caldaia**, **Cronotermostati ECHO BUS** e **Storico mandata**; sono nascosti header, tab *Parametri* e la sezione *Dati dalla scheda*.
4. Nel pannello tablet (es. `/config/www/panel/pannello.html`) si può aggiungere un pulsante/pagina con:
   ```html
   <button data-page="7">Caldaia</button>
   ...
   <section class="page" id="pageCaldaia">
     <iframe id="caldaiaFrame" title="Caldaia"
       style="flex:1;width:100%;height:100%;min-height:0;border:0;border-radius:18px;background:#080c12;display:block"></iframe>
   </section>
   ```
   e in `setPage(n)` caricare l'iframe al primo accesso: `if (n === 7) { var cf = $('caldaiaFrame'); if (cf && !cf.getAttribute('src')) cf.setAttribute('src', '/local/caldaia/index.html?embed=1'); }`.
   La pagina e i file `data.json`/`storico.csv` sono statici sotto `/local/` (senza login): esporli solo in LAN o dietro accesso protetto.

## Note

- Il flag `input_boolean.caldaia_modifica_abilitata` è **OFF di default**: senza di esso nessuna scrittura manuale dei parametri è possibile. La dashboard NAS permette di attivarlo/disattivarlo (con conferma) via `cgi-bin/caldaia_flag.sh`.
- Il **warmup dinamico** si disattiva con `input_boolean.caldaia_warmup_dinamico = off` e si regola con `input_number.caldaia_warmup_caldo` (default 4 min) e `input_number.caldaia_warmup_soglia` (default 55 °C). Scrive solo `WARMUP TIME` (0x0154) prima dell'ON (solo se l'acqua è calda) e lo riporta a 10 min dopo l'OFF; non usa il flag di modifica manuale. Vedi [`../docs/ridurre-consumi.md`](../docs/ridurre-consumi.md).
- **Forzatura OFF dal pulsante Caldaia ON/OFF**: spegnendo `switch.caldaia_seriale` da HA si imposta `input_boolean.caldaia_forzatura_off = on`; l'automazione dei cronotermostati non riaccende più la caldaia finché non si riaccende il pulsante (che azzera la forzatura). Lo spegnimento automatico per crono tutti off non imposta la forzatura.
- **Pulsante dedicato “Forza spegnimento”** (`switch.forza_spegnimento`): ON = spegne la caldaia e attiva la forzatura; OFF = rilascia la forzatura e torna il controllo automatico dei crono. È nella dashboard HA *Caldaia* (Panoramica) e nella pagina `/local/caldaia/index.html?embed=1` del tablet (pulsante in alto nello spaccato, visibile quando la pagina è servita da HA con sessione valida).
- La **modalità caldaia** è in `sensor.calgary_modo` / `sensor.calgary_flag_16` (0x0016): `0` = **Modula Potenze** (set acqua 64–68 °C, corretta con ON/OFF via seriale), `1` = **ClimaComfort** (set ambiente dal radiocomando; senza sonda `Air --°C` la scheda resta in P1 → termosifoni tiepidi). Per cambiarla: `script.caldaia_modula_potenze` / `script.caldaia_clima_comfort` (o `python3 /config/scripts/caldaia_modo.py modula|comfort|status`). Dettagli in [`../docs/mappa-eeprom.md`](../docs/mappa-eeprom.md).
- I sensori pubblicati hanno gli id `sensor.calgary_*` (`tm_num`, `set`, `tfumi`, `cand_1bd`, `cand_16e`, `tb`, `potenza`, `aria`, `pascal`, `consumo_reale`, `consumo`, `autonomia`, `flag_on`, `flag_raw`, `flag_16`, `modo`, `ora`, `start_ac`, `pell_kg`, `kg`, `time_go_p1…p5`).
- `sensor.calgary_flag_on` normalizza lo stato della scheda (`0x000E` = 1 o 2 → 1); `sensor.stato_caldaia` legge il flag reale della scheda (non il solo switch HA) e l'automazione `caldaia_sync_stato_reale` riallinea lo switch se la caldaia viene accesa/spenta localmente.
- La dashboard di esempio richiama `climate.edilkamin` (NSPanel) e i `binary_sensor.cronotermostato_*`: adatta i nomi alle tue entità.
- Dettagli sul protocollo e sulla mappa parametri: [`../docs/protocollo-omnicard.md`](../docs/protocollo-omnicard.md), [`../docs/mappa-eeprom.md`](../docs/mappa-eeprom.md).
