# Mappa EEPROM/RAM Calgary LX64 — prime corrispondenze (30/12/2026)

Dump: `docs/dump/eeprom_E_0000-0400.bin` (letto con protocollo Omnicard `E`,
blocchi 0x0E + 0x32, vedi `tools/calgary_link.py`).
Confronto con i valori reali letti dal pannello il 28/12/2026
(`docs/video-pannello-2026-12-28.md` → sez. 12 di `parametri-calgary.md`).

Legenda: ✅ = corrispondenza certa (valore unico e coerente), ~ = probabile.

| Offset | Tipo | Valore | Parametro | Conf. |
|---|---|---|---|---|
| 0x0000–0x000D | 14 B | `4A AD 01 60 04 17 0A 04 61 46 52 6F 01 00` | blocco identità (J, fw 0.96, "aFRo") | ✅ |
| 0x002E | u8 | 32 | Air AR (32 g/s) | ~ |
| 0x002F | u8 | 35 | ? | |
| 0x0030–0x0034 | u8 ×5 | 25 28 31 35 38 | **Air P1…P5** (25/28/31/35/38) | ✅ |
| 0x0037 | u8 | 90 | **F.smoke OFF** (90′) | ✅ |
| 0x003C–0x0097 | 7×(6+6+1) B | 0C×6 1E×6 00 ripetuto | probabile tabella timer settimanale (7 giorni) | ~ |
| 0x00B1–0x00B9 | u16 LE ×5 | 320, 480, 620, 700, 850 | ? (5 soglie: da verificare) | |
| 0x00BB–0x00C4 | u16 LE ×5 | 110, 130, 150, 175, 210 | **TempTest 1…5** (T2=130, non 150) | ✅ |
| 0x00C5 | u8 | 60 | Time Reg. 60 s | ~ |
| 0x00C6–0x00CA | u8 ×5 | 23 25 29 32 36 | **Air 1Low…5Low** | ✅ |
| 0x00CB–0x00CF | u8 ×5 | 28 31 35 40 44 | **Air 1High…5High** | ✅ |
| 0x00D0–0x00D8 | u16 LE ×5 | 80, 100, 120, 140, 160 | **PASCAL P1…P5** | ✅ |
| 0x00DA | u8 | 1 | ? (flag) | |
| 0x00DB, 0x00DC | u8 | 40, 40 | PASCAL CLOCK / PASCAL caldo (40) | ~ |
| 0x00DD | u16 LE | 230 | **AC min.** (230 Pa) | ✅ |
| 0x00DF | u16 LE | 330 | **AC max.** (330 Pa) | ✅ |
| 0x00E2 | u16 LE | 3000 | T.max E. (3000) | ~ |
| 0x00E4 | u16 LE | 1000 | **Serv.UTE** (1000 kg) | ✅ |
| 0x00E6 | u16 LE | 1917 | **Pell. Kg CAT** (il 28/12 era 1884 → cresce) | ✅ |
| 0x00EA | u16 LE | 713 | **Start AC N°** (il 28/12 era 703 → cresce) | ✅ |
| 0x00EE–0x00F6 | u16 LE ×5 | 147, 139, 101, 52, 44 | **Time Go P1…P5** (P1=143 e P3=100 il 28/12) | ~ |
| 0x000E | u8 | 00 | probabile **stato ON/OFF** (0 = spento): l'esempio di Torsten `@E000EWB0101!!` scrive 01 qui | ~ |
| 0x00EF–0x0103 | u16 LE | 147,139,101,52,44,513,615,377,103,78… | contatori/timer vari (Time Go P1=147?) | |
| 0x011D–0x0126 | u16 LE ×5 | 40, 60, 80, 100, 120 (`28 00 3C 00 50 00 64 00 78 00`) | **Plus 1…5 time** (40/60/80/100/120 s) | ✅ |
| 0x0104–0x010D | u16 LE ×5 | 1200, 1200, 900, 900, 600 | **Wash Timer 1…5** (s) → display 20'/20'/15'/15'/10' ✅ |
| 0x010E–0x0112 | u8 ×5 | 10, 15, 10, 15, 10 | **Wash Time 1…5** (s) ✅ |
| 0x0113–0x011C | u16 LE ×5 | 1800 ×5 | **Plus 1…5 timer** (s = 30') ✅ |
| 0x012F | u8 | 90 | da verificare (0x5A) | |
| 0x0131–0x0179 | misto | … | da verificare (resto della zona parametri) | |

| 0x0139–0x0140 | u16 LE ×4 | 20, 20, 20, 20 | da identificare | ? |
| 0x0141, 0x0143 | u16 LE | 400, 380 | da identificare | ? |
| 0x0191–0x019A | u16 LE ×5 | 650, 630, 610, 590, 570 | tabella 5 valori (−20): da identificare (curve?) | ? |
| 0x01A1–0x01AA | u16 LE ×5 | 550, 480, 390, 237, 30 | tabella 5 valori: da identificare | ? |

## Osservazioni dalla capture del 30/12 (menu → avvio caldaia)

- **11:15:30 — disattivazione cronotermostato dal menu**: `0x016A: 01 → 00`
  (poi stabile). Candidato forte: flag "termostato esterno/cronotermostato abilitato".
  Nello stesso momento (11:15:35–40) riscrittura transitoria di 0x32–0x5F poi ripristinata.
- **11:17:39 — comando di accensione**: `0x000E: 00 → 01`;
  `Start AC N° (0x00EA): 716 → 717`. Da qui la caldaia parte (prima, con
  0x016A=01 e TERMOST. STATO OFF, il comando ON veniva perso/azzera).
- **Valori runtime durante l'avvio** (cambiano ogni pochi secondi):
  - `0x01A5` (u16 LE) contatore crescente (0 → …), circa +1 ogni 1–2 s
  - `0x01A9` countdown/valore che oscilla (0x60 → 0 → 0x60…)
  - `0x01A1`/`0x01A2` coppia (es. C8 00 → 2C 01 → 26 02…)
  - `0x016E` cresce lentamente (0x21 → 0x2A…)
  - `0x01BD/0x01BE` cresce (0x14 → 0x4F in ~13 min) → probabile temperatura fumi
  - `0x01B1/0x01B3`, `0x01BA…0x01BF` vari
- 11:31 stato: schermo `WARMUP` / `Avvio WARMUP`, `P5`, `Tm 40`,
  flag 0x0E=1, flag 0x16=0, Start AC 717.

## Parametri EEPROM — nuovi riscontri (dump serale 30/12)

Confronto coi default del manuale service (`parametri-calgary.md`):

| Offset | Tipo | Valore | Parametro | Conf. |
|---|---|---|---|---|
| 0x0023–0x0024 | u16 | 70 | **Delta S.** (default 70) | ✅ |
| 0x0025–0x0026 | u16 | 60 | **T.Start** (default 60) | ✅ |
| 0x0027–0x0028 | u16 | 320 | **T.Stop** (default 320) | ✅ |
| 0x00E2–0x00E3 | u16 | 3000 | **T.max E.** (default 3000) | ✅ |
| 0x0104–0x010C | u16 ×5 | 1200, 1200, 900, 900, 600 | **Wash Timer 1…5** (s) = 20/20/15/15/10 min ✅ |
| 0x00EE–0x00F6 | u16 ×5 | 149, 140, 101, 52, 44 (variano) | **Time Go P1…P5** (runtime, contatori ore per potenza) | ~ |
| 0x011D–0x0126 | u16 ×5 | 40, 60, 80, 100, 120 | **Plus 1…5 time** (s) ✅ |
| 0x0137 | u8 | riserva kg (13 dopo il reset a 15) | **Riserva pellet** contabile (scritta a 15 il 30/12 18:08) | ✅ |

Secondo blocco (stesso dump serale, confronto coi default del manuale):

| Offset | Tipo | Valore | Parametro | Conf. |
|---|---|---|---|---|
| 0x0139–0x0140 | u16 ×4 | 20, 20, 20, 20 | **Delta P2…P5** = 2,0 °C (×10) | ~ |
| 0x0141 | u16 | 400 | **START PUMP** 40,0 °C (×10) | ~ |
| 0x0143 | u16 | 380 | **STOP PUMP** 38,0 °C (×10) | ~ |
| 0x0145 | u8 | 2 | **CO CLIMA DELTA** 2 °C (dai log: 2→1→0→2) | ~ |
| 0x0146 | u8 | 100 | ? 100↔90 (COCLEA ? WORK) | ~ |
| 0x014A | u8 | 30 | **TIMEOUT ECO** 30 s | ~ |
| 0x014B–0x014C | u16 | 900 | **Time Fan OFF** 15 min (900 s) (dai log 900↔890) | ✓ |
| 0x014D | u8 | 0 | **STOP ECO.T.** OFF (dai log 0↔1) | ~ |
| 0x014E | u8 | 1→0 | **BUZZER** (01→00 = OFF) | ~ |
| 0x014F | u8 | 1 | flag ON (Comfort clima / RGS.RIVA?) | ~ |
| 0x0150–0x0151 | u16 | 850 | **LOAD 2°C T.MAX** 85,0 °C (×10) | ~ |
| 0x0152–0x0153 | u16 | 60 | **LOAD 2°C TIME** 60 s | ~ |
| 0x0154 | u8 | 10 | **WARMUP TIME** 10 min | ~ |
| 0x0155 | u8 | 30 | **TIME UP POWER** 30 s | ~ |
| 0x0156 | u8 | 30 | **TIME DN POWER** 30 s | ~ |
| 0x0157 | u8 | 100 | COCLEA 2 WORK 100 % (candidato) | ~ |
| 0x0160–0x0161 | u16 | 50 | **Corrente Min** 50 | ~ |
| 0x0162–0x0163 | u16 | 400 | **Corrente Max** 400 | ~ |
| 0x0165 | u8 | 13 | **Brake Time** 13 (Calgary; default 7) | ~ |
| 0x016A | u8 | 0 | **Termostato esterno/crono abilitato** (1=on, 0=off): 0 necessario per ON seriale | ✅ |

### Pellet (%) — 0x0095–0x00BA (verificato coi fotogrammi del video, 31/12/2026)

| Offset | u16 ×10 (%) | Parametro |
|---|---|---|
| 0x0095–0x009E | 180, 310, 440, 570, 700 | **P1…P5** = 18, 31, 44, 57, 70 % |
| 0x009F, 0x00A1, 0x00A3 | 200, 300, 550 | **AC 20, AR 30, PW 55 %** |
| 0x00A5–0x00AE | 150, 260, 370, 480, 600 | **P1L…P5L** = 15, 26, 37, 48, 60 % |
| 0x00AF–0x00B0 | 220 | **P1H** = 22 % |
| 0x00B1–0x00B8 | 320, 480, 620, 700 | **P2H…P5H** = 32, 48, 62, 70 % |
| 0x00B9–0x00BA | 850 | **Coclea MAX 85 %** (pagina "Coclea_ MAX 85%") |
| 0x00BB–0x00C4 | 110, 130, 150, 175, 210 | **TempTest 1…5** (°C) ✅ |

> Nota 31/12: i burst di fotogrammi del video (`%TEMP%\opencode\burst\`) mostrano la sequenza
> reale AC 20%, AR 30%, PW 55%, P1 18%, P3 44%, P5 70%, P2L 26%, P4L 48%, P1H 22%, P3H 48%,
> P4H 62%, P5H 70%, "Coclea MAX 85%". Le trascrizioni precedenti (PW 59, AR 88) erano
> letture sbagliate del display multiplexato → tutti i valori combaciano col dump.

### Wash / Plus — decifrati il 31/12 (dai fotogrammi del video)

| Offset | Tipo | Valore | Parametro |
|---|---|---|---|
| 0x0104–0x010C | u16 ×5 | 1200, 1200, 900, 900, 600 | **Wash Timer 1…5** (s) = display 20', 20', 15', 15', 10' ✅ |
| 0x010E–0x0112 | u8 ×5 | 10, 15, 10, 15, 10 | **Wash Time 1…5** (s) ✅ |
| 0x0113–0x011C | u16 ×5 | 1800 ×5 | **Plus 1…5 timer** (s = 30') ✅ (pagina "Plus N timer 30") |
| 0x011D–0x0126 | u16 ×5 | 40, 60, 80, 100, 120 | **Plus 1…5 time** (s) ✅ |
| 0x0127–0x012E | u8 ×8 | 0 | ADJ.TC/TB/TM/PASC/TCON = 0 + Code CLR Time 0 ~ |
| 0x012F | u8 | 90 | Door open 90 % / T.MAX H2O 90 °C ~ |
| 0x0133 | u8 | 45 | Load Pel 45 s ~ |
| 0x0135 | u8 | 60 | AC Final Wash 60 s ~ |
| 0x0136 | u8 | 1 | flag ON |
| 0x0138 | u8 | 15 | Clock CLR Time 15 / Time Go C1 ~ (dai log: cambia 15↔16) |
| 0x0145 | u8 | 2 | **CO CLIMA DELTA 2 °C** ~ (dai log: 2→1→0→2→1→2) |
| 0x0146 | u8 | 100 | ? (dai log: 100↔90) — COCLEA 2 WORK 100%? |
| 0x0148 | u8 | 0 | ? (dai log: 0→10→20→10→0) — parametro con passo 10 |
| 0x014B | u16 | 900 | **Time Fan OFF** ✓ (dai log: 900↔890) |
| 0x014D | u8 | 0 | **STOP ECO.T.** (OFF; dai log: 0↔1) ~ |
| 0x014E | u8 | 1→0 | **BUZZER** ~ (01→00 quando messo OFF; al 31/12 18:36 ancora 00) |
| 0x014F | u8 | 1 | flag ON (Comfort clim. / RGS.RIVA…) ~ |
| 0x0158–0x015F | u8 ×8 | 75, 15, 14, 0, 0, 1, 6, 0 | parametri/flags minori da confermare |
| 0x0164 | u8 | 0 | Eventi Cor. OFF ~ |
| 0x0166–0x0167 | u16 | 50 | ? |
| 0x0168–0x0169 | u16 | 336 | **temp C2 = 33,6 °C** ✅ (video "temp C2 33.6°") |
| 0x016A | u8 | 0 | **Termostato esterno/crono** (0=off, serve per ON seriale) ✅ |

### Blocchi runtime ancora aperti (0x0170–0x01AF, da dump spento/acceso)

- `0x0170–0x0181`: misto. 0x170=08, 0x171=09 (C1?), 0x172=00, 0x174=06, 0x17A=02, 0x17B=03,
  0x17C–0x17E=08 08 08, 0x180=06, 0x181=00; **live**: 0x173 (85→99), 0x175–0x176 u16 crescente
  (1783→1787→1790→1796, contatore/ore), 0x177–0x179, 0x17F (08/0A).
- `0x0182–0x0190`: **00 con caldaia spenta, FF×15 quando è accesa** (buffer di stato).
- `0x0191–0x019A`: 5 u16 [680,660,640,620,600] (in un dump [650,630,610,590,570]) — ignoto.
- `0x019B–0x01AF`: runtime autoregolazione (0x1A1, 0x1A5–0x1A9, 0x1AB–0x1AF cambiano al secondo;
  0x19D/0x19E variano con lo stato; 0x19C=FF quando spenta).
- `0x01B0–0x01FF`: runtime noto (0x1B9 potenza, 0x1BA aria, 0x1BD/1BE, 0x1C4/1C5 fumi, ecc.).
- Flag (BUZZER, Comfort, Priority, BOILER, QUAKE, ENCODER…): candidati 0x136=1, 0x14E=1,
  0x14F=1, 0x15D=1, 0x16D=1 e 0x147–0x149=0, 0x15B/0x15C=0, 0x15F=0, 0x164=0, 0x16B/16C=0 —
  da confermare con un diff cambiando un flag dal pannello.
- Tipi protocollo **M, S, C, G, I, L**: viste con offset della stessa immagine (nessuna tabella nuova).

## Nuove memorie e viste del protocollo (31/12/2026)

Scoperta fatta fuzzando il campo *tipo* del frame (`@<tipo><addr>RB<len>!!`): oltre a `E`, `M`,
`S`, `Y` rispondono anche **`C`, `G`, `I`, `L`, `X`** (le altre lettere/ASCII danno NAK
`@\x15 3 \r`). Non sono comandi nuovi: sono **viste con offset** sulla stessa immagine
RAM/EEPROM letta da `E` (verificato incrociando i dump):

| Tipo | Vista (addr 0 = immagine E all'offset) | Note |
|---|---|---|
| `E` | +0x0000 | vista base (RAM: parametri di lavoro 0x000–0x3CF, runtime, ring buffer, coda .data/stringhe a 0xF8A0–0xFFFF) |
| `L` | +0x016F | |
| `C` | +0x0182 | |
| `M` | +0x01B0 | |
| `S` | +0x01D9 | |
| `G` | −0x00C1 (= 0xFF3F) | |
| `Y` | zona orologio (base ~0xFFBA) | formato data/ora, non memoria lineare |
| `I` | **stream**: ignora l'indirizzo, parte da 0xFD4F e avanza di 16 byte per lettura | |
| `X` | **EEPROM vera 2 KB** (specchiata ogni 0x800), indipendente dalla vista E | vedi sotto |

### `X` = EEPROM 2 KB (dump `docs/dump/eeprom_X_0000-0800.bin`)

- `X[0x000–0x251]` = **log di 99 record da 6 byte** = data/ora:
  `[sec][giorno][mese][anno−2000][ora][min]`. È un **ring buffer**: in ordine cronologico
  va da 29/06/2016 … 10/09/2016, poi 24/12/2026 16:25 → … → 30/12/2026 08:15:10.
  **Aggiornamento 31/12**: aggiunti 2 record (posizioni 26, 27) = **31/12/2026 06:52:02** e
  **31/12/2026 14:39:02** (sovrascritti i 2 più vecchi del 2016): coincidono con gli
  spegnimenti della caldaia quando la **riserva pellet era a 0** (la caldaia si è fermata da
  sola col crono ancora ON; poi ricaricata). Ipotesi: log di **arresti per fine pellet /
  allarmi**, non di tutte le accensioni (i tanti on/off del 30-31/12 non sono tutti nel log).
- `X[0x252–0x40F]` = 0xFF (libero).
- `X[0x410–0x7FF]` = **copia persistente del blocco parametri** letta da `E[0x000…]`
  (X[0x410+k] = E[k]): è lì che il firmware salva i parametri in EEPROM (verificato:
  X[0x440] = E[0x30] = Air P1). E 0x3D0–0x3FF invece è ring buffer RAM (non EEPROM).
- **Nessuna traccia dei Pellet** nemmeno in X.

### RAM alta 0xF800–0xFFFF (dump `docs/dump/ram_E_F800-FFFF.bin`)

Non è flash: è la RAM del firmware (copia `.data` + variabili). Contiene stringhe e
costanti del firmware (formati UI: `COCLEA 1%3d g/s`, `Cor.%4d Err. %02x`, `Pellet Kg`,
`Tb`, `Tc`, `C1/C2`, `T. CONS.`, `AUTO:%d`, `ERROR\nP1 -> P%d`, `@%c%04X%c`…) e tabelle
(es. 0xFF00: record da 5 byte; 0xFF80+: struttura con l'orologio a 0xFFBA).
Il **codice firmware (flash ATmega64)** NON è leggibile da questi comandi: E/M/S/C/G/I/L/X/Y
espongono solo RAM/EEPROM. Per il dump del codice servirebbe AVR ISP (connettore `MODULE ISP`,
USBasp/Stk500 come Omnicard) oppure il bootloader (XMODEM solo scrittura).

## Temperature (confermate 30/12/2026)

- **Tm (mandata)** = `0x021E–0x021F` u16 LE ÷ 10 (°C): es. 532 → 53,2 (display `Tm 53`).
- **Ritorno** = `0x016E` u8 (°C): ~12–15 °C sotto Tm durante avvio (es. Tm 62, 0x16E 38),
  a riposo 0.
- **T fumi Tc (termocoppia)** = **`0x01C4`** u8 (°C), seconda copia `0x01C5` (~+1): sul pannello
  la voce `Tc` (es. `Tc 178`) coincide con 0x01C4 (verificato 30/12 12:54: pannello 178,
  0x01C4=178, 0x01C5=179). In P2 con Tm 67 vale ~173–179.
- **`0x01BD` / `0x01BE`** = valore interno (19–20 a riposo, 44→104 in accensione, ~87–95 in P2),
  **non è la termocoppia Tc**: da identificare (forse media/valore di regolazione fumi).
  Tenuto in log come `cand_1bd`.

## Combustione / aria / potenza (30/12/2026)

- **Potenza attuale** = `0x01B9` u8 (1…5 = P1…P5): verificato P2→2, P4→4, P3→3.
- **Portata aria** = `0x01BA` u8 (g/s): 28–29 in P2 (setpoint Air P2=28), 36 in P4 (Air P4=35),
  44 in accensione; a riposo 0.
- **PASCAL misurato** = `0x0212–0x0213` u16 LE (Pa), copia in `0x0216`: 100–101 in P2
  (setpoint 100), 146 in P4 (setpoint 140); = 0 prima dell'avvio.
- **Riserva pellet (Kg)** = **`0x0137`** u8 (kg): verificato col display (13:02 `Kg 96` ↔ 0x0137=96;
  17:49 `Kg 89` ↔ 0x0137=89). **È la "riserva" contabile della scheda** (memoria dei sacchetti
  dichiarati col tasto carico pellet/riserva meno il consumo stimato), **non** il pellet fisico
  nel serbatoio (test 30/12: ~15 kg reali, display 89). Il testo del display non è affidabile
  per kg (in RAM restano più pagine vecchie: per questo `sensor.calgary_kg` restava a 90 mentre
  il display era 89). In dashboard la tile si chiama "Riserva (scheda)".
- Dal display (testo in RAM): `Kg 95 h 48` = **autonomia (h)** calcolata dalla scheda sul consumo
  attuale (P2: h 48 → 1,98 kg/h; P3: h 28 → 3,39 kg/h; P1: h 80 → 1,12 kg/h).
  In **accensione/WARMUP (P5)** la pagina mostra un **countdown** in secondi al posto di `h`
  (es. `Kg 89  499`) → stima kg/h non disponibile → `autonomia`/`consumo` = `n/d`.
- **Consumo reale**: delta del contatore `Pell. Kg CAT` (0x00E6, step da 1 kg) sul tempo
  acceso: tick 1918→1919→1920→1921 a 11:41, 12:19, 12:43, 13:03 → 3 kg in 82 min = 2,2 kg/h
  (≈ 10 kW termici, 1 kg pellet ≈ 4,8 kWh). P1 (minimo) ≈ 1,5 kg/h ≈ 7 kW.

## Modalità di lavoro: `0x0016` (verificato 01/01/2027)

`0x0016` (RAM, letto anche come `flag_16`) è il flag della **modalità di lavoro**:

| Valore | Modalità | Display | Comportamento |
|---|---|---|---|
| `0` | **MODULA POTENZE** | `Tm xx°C / Set yy°C` (acqua) | la caldaia modula P5→P1 per inseguire il set **acqua** (tasti +/−) |
| `1` | **CLIMA COMFORT** | `Air --°C / Set 20°C` (ambiente) | obiettivo = temperatura **ambiente** dal radiocomando; se manca il segnale (`Air --°C`) o l'ambiente è raggiunto → resta in **P1** |

- Verificato sul campo: `0x0016` era `0` in MODULA POTENZE (dump 30/12 con display `Set 68°C`) e `1` in CLIMA COMFORT (dump 31/12 con display `Set 22°C`, P1 Tm57).
- Il 01/01/2027 alle 12:37 è passato a `1` → la caldaia è rimasta in P1 (Tm scesa da 67 a 53 °C con Set acqua 68). Scrivendo `@E0016WB0100!!` (0) **da seriale** il display è passato subito a `Tm 58°C / Set 64°C` e la potenza da P1 a P2 → P3 (aria 25→32 g/s, Pascal 77→128).
- Causa tipica dei termosifoni tiepidi: caldaia in CLIMA COMFORT senza radiocomando/sonda ambiente (`Air --°C`) → P1 forzato. Per usare il controllo ON/OFF via seriale/HA la modalità corretta è **MODULA POTENZE** (`0x0016=0`) con set acqua 64–68 °C.

## Setpoint acqua: `0x001D` e tabella soglie potenze `0x0191..0x019A` (verificato 01/01/2027)

- **`0x001D` (u16 LE, ×10)** = setpoint acqua in decimi di °C: `680` = 68,0 °C, `640` = 64,0 °C, `670` = 67,0 °C. Scrittura: `@E001DWB02<lo><hi>!!` (es. 670 → `9E 02` → `@E001DWB029E02!!`); verificata con rilettura, il display passa subito a `Tm xx°C / Set 67°C`.
- **`0x0191..0x019A` (5 × u16 LE)** = tabella soglie di salita potenza, ricalcolata dal firmware = `[Set, Set−DeltaP2, Set−DeltaP3, Set−DeltaP4, Set−DeltaP5]`: con Set 64 → `[640, 620, 600, 580, 560]`; con Set 67 → `[670, 650, 630, 610, 590]` (Delta P2..P5 = 20 = 2,0 °C in `0x0139..0x013F`).
- **Effetto pratico (droop)**: la potenza sale di un gradino quando `Tm` scende sotto la soglia (P2 a Set−2, P3 a Set−4, P4 a Set−6, P5 a Set−8) e riscende con isteresi ~2 °C. Con entrambe le zone aperte la caldaia si assesta **2–3 °C sotto il set**: con Set 64 l'acqua resta ~61 °C (P2/P3, verificato 20:00–20:50); per avere ~64 °C reali impostare **Set 67–68 °C**. Alzare i `Delta P` riduce i cambi potenza ma aumenta lo scostamento; abbassarli lo riduce.

## Note

- I multi-byte sono **little-endian** (es. `6E 00` = 110).
- Alcune zone sono **RAM viva**: tra due letture a pochi secondi cambiano
  0x01BF, 0x01C6, 0x01CA, 0x01F2–0x01FA, 0x0201–0x020F, 0x022A–0x022D,
  0x025E–0x0263, 0x0270–0x0275; da ~0x0290 stringhe del display
  ("OFF", "Tb --.-&P1 Tm87&", "Set 65", "Kg 66", ora) e da ~0x032C il buffer RX.
- I contatori (Pell. Kg CAT, Start AC N°, Time Go…) cambiano da soli: utili
  come "oracolo" per validare la mappa.
- **Per confermare il resto**: cambiare UN parametro dal pannello (es. Time Reg
  60→61), rifare il dump e vedere quale byte si è mosso. Oppure confrontare due
  dump a distanza di giorni.
