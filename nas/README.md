# Dashboard indipendente su NAS/Linux (spaccato animato)

Pagina statica + CGI per BusyBox/httpd (testata su Iomega StorCenter ix2), senza Home Assistant sul client. I dati vengono presi dall'API REST di Home Assistant una volta al minuto da un cron sul NAS.

## Come funziona

```
 cron ogni minuto → caldaia-snap.sh
   ├─ legge da HA (token in /etc/caldaia_token, URL in /etc/caldaia_ha_url)
   │    sensori sensor.calgary_*, stato/programma/flag/crono, climate.edilkamin,
   │    sensor.caldaia_parametri (attributo vals)
   └─ scrive dashboard/caldaia/data.json + storico.csv (ultime 48 h, righe "ts;stato;tm;set;pot;consumo")

 browser → index.html (polling data.json ogni 15 s)
   ├─ scheda "Spaccato caldaia": SVG animato + storico + cronotermostati + dati scheda
   └─ scheda "Parametri": tabella completa, flag scrittura, modifica inline
          scrittura  → cgi-bin/caldaia_set.sh?addr=..&size=u8|u16&val=..
                       → HA script.caldaia_scrivi_diretto (flag, limiti, backup, log, rilettura)
          flag       → cgi-bin/caldaia_flag.sh?on=1|0|get
                       → input_boolean.caldaia_modifica_abilitata / lettura stato
```

### Lo spaccato

- **Serbatoio pellet** con livello in base ai kg reali, **coclea** con vite e pellet, **braciere** con braci, **fiamma** multistrato con turbolenza (filtro SVG `feTurbulence` + `feDisplacementMap`), **camera di combustione**, **scambiatore**, **aspiratore fumi** + canna, **ventola aria**, **pompa** con motore, **radiatore** con passaggio acqua a serpentina.
- **Colori acqua** da temperatura (mandata/ritorno) e potenza: P1 tenue, P5 brillante.
- **Velocità animazioni** in base alla potenza P1…P5 (P1 più lenta, P5 più veloce): acqua, pompa, ventole, fumo, fumi nello scambiatore, coclea, aria, fiamma. A caldaia spenta tutto è fermo (restano i colori statici).
- **▶ Anteprima**: simula P1 in locale (fiamma, fumo, ventole…) senza inviare nulla alla caldaia.
- Nel radiatore il flusso percorre le alette cambiando colore dalla mandata al ritorno.

## File

| File | Ruolo |
|---|---|
| `build_dashboard.py` | Genera `site/index.html` (legge GROUPS/COLORS da `../ha/www/caldaia-param-table.js`) |
| `site/index.html` | Pagina generata (spaccato + parametri) |
| `caldaia-snap.sh` | Cron 1 min: HA → `data.json` + `storico.csv` |
| `cgi-bin/caldaia_set.sh` | Scrittura parametro via HA (`script.caldaia_scrivi_diretto`) |
| `cgi-bin/caldaia_flag.sh` | Lettura (`?on=get`) / attivazione (`on=1`) / disattivazione (`on=0`) flag modifica |
| `deploy_nas.py` | Deploy SSH (paramiko): copia file, token, URL HA, riga cron; esegue uno snapshot |
| `portal-card.html` | Card di esempio per un portale locale (dashboard-rete) |

## Rigenerare e distribuire

```bash
pip install paramiko
python nas/build_dashboard.py          # rigenera nas/site/index.html
# Anteprima locale: apri nas/site/index.html (senza data.json mostra i valori "--")

export NAS_HOST=<IP_NAS> NAS_USER=root NAS_PASS='...'
export HA_URL=http://<IP_HOME_ASSISTANT>:8123
export HA_TOKEN_FILE=/config/.caldaia_token   # oppure HA_TOKEN=...
python nas/deploy_nas.py
```

`deploy_nas.py` copia in:
- `/usr/local/sbin/caldaia-snap.sh` (755)
- `/var/www-redirect/cgi-bin/caldaia_set.sh`, `caldaia_flag.sh` (755)
- `/var/www-redirect/dashboard/caldaia/index.html` (644)
- `/etc/caldaia_token` (600), `/etc/caldaia_ha_url` (644)
- cron: `* * * * * /usr/local/sbin/caldaia-snap.sh` in `NAS_CRON_FILE` (default `/etc/nas-ddns/cron/root`, se esiste)

### Note BusyBox / StorCenter

- Su questo kernel `busybox wget -T N` e l'applet `timeout` possono andare in **segfault**: gli script usano `timeout N busybox wget -q` (applet busybox sotto `timeout` esterno) e nessun `wget -T`.
- `caldaia-snap.sh` richiede che HA sia raggiungibile dal NAS; i parametri `vals` vengono presi da `sensor.caldaia_parametri` (se manca, il JSON resta valido con `vals: {}`).
- La pagina non ha autenticazione: va esposta solo in LAN o dietro reverse proxy con auth. Il token HA è salvato solo sul NAS (`/etc/caldaia_token`) e non compare nella pagina.
- Per il deploy su altri httpd: basta servire `site/` e `cgi-bin/` e adattare i percorsi in testa a `caldaia-snap.sh` / `deploy_nas.py`.
