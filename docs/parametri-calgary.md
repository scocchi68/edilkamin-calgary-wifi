# Parametri Calgary — mappa completa

Trascrizione dei fogli del manuale service forniti dal tecnico
(5 pagine: schema collegamenti, tabella parametri, regolazioni, collaudo).

> ⚠️ **AVVERTENZA**
> Nomi e valori sono trascritti **a vista dalle foto**: la struttura è
> affidabile, i singoli numeri vanno **ricontrollati sul cartaceo** prima di
> usarli. Nelle foto la colonna "Descrizione" risulta **sfalsata di una riga**
> rispetto ai nomi, quindi le descrizioni non sono abbinate riga per riga.
> **Non usare questa tabella per "ripristinare i valori di fabbrica".**

---

## 1. Schema elettrico — connettori della scheda

Dal foglio "Collegamenti scheda Calgary-Orlando":

| Connettore | Funzione |
|---|---|
| `TERMOCOPPIA` | sonda fumi (termocoppia) |
| `VACUOMETRO` | sensore di pressione/depressione |
| `RPM FUMI` | giri estrattore fumi |
| `RPM COCLEA 1` / `RPM COCLEA 2` | giri dei due motoriduttori |
| `RPM AMBIENTE` | giri ventola ambiente |
| `FLUX-3` / `FLUX-4` | sensori di flusso |
| `NTC 1` / `NTC 2` | sonde di temperatura |
| `COCLEA 1` / `COCLEA 2` | motoriduttori coclea |
| `VENT-AUX` | ventola ausiliaria |
| `CONSOLLE` | connettore **10 pin** (2x5): **9 fili → presa DB9 `SERIALE`** sul retro (pin 5-6 = contatto ON; pin 2 = probabile linea dati) |
| `RADIO TX RX` | modulo radio/telecomando |
| **`RS485`** | **bus seriale a 2 fili** |
| `AUX` | ingresso ausiliario |
| `BOILER` | gestione caldaia/accumulo |
| `SOS` | uscita allarme |
| `ENCODER` | manopola/encoder |
| `SONDA SCHEDA` | sonda temperatura scheda |
| `MODULE ISP` | connettore di programmazione firmware |

E in alto: **"Impostare i ponticelli SW2-SW3-SW4 come indicato in rosso
(rettangolo = ponticello)"** — sono i jumper di configurazione hardware
(foto 2: i due pad indicati dalle frecce rosse).

> Nota importante: **`RS485` e `CONSOLLE` sono due connettori diversi.**
> Il bus 485 non è il pannello: è una porta a sé.

---

## 2. Accesso al menu

Password del menu protetto: **`-13`** (confermata sul campo sulla Calgary LX64).

---

## 3. Collaudo a freddo (attiva un componente alla volta)

Dalla pagina "REGOLAZIONI CALGARY":

| Codice | Test | Tipo |
|---|---|---|
| `C1 Start reset` | — | azione |
| `C2 Fan smoke` | ventola fumi | attuatore |
| `C3 Coil pellet 1` | coclea 1 | attuatore |
| `C4 Coil pellet 2` | coclea 2 | attuatore |
| `C5 Pump 230` | circolatore | attuatore |
| `C6 Check Termoco` | termocoppia (auto-check) | lettura |
| `C7 Check sonda` | sonda temperatura (auto-check) | lettura |
| `C8 Temp. Ambiente` | temperatura ambiente | lettura |
| `C9 Temp.2` | seconda sonda | lettura |
| `C10 Temp.C2` | terza sonda | lettura |
| `C11 VACUOMETRO` | pressione | lettura |
| `C12 FLOUX` | flusso | lettura |
| `C13 CLOCK` | orologio | lettura |
| `C14 Input` | ingressi | lettura |
| `C15 Start reset` | — | azione |

### Visualizzazione valori (diagnostica in tempo reale)

`Reset` · `Visualizz.Valori` · **`Verifica Fumi`** · **`Verifica Valori`** ·
**`Temp. C2`** · **`T.BOARD`** · **`PASCAL`** · `Ctrl. E22` ·
`Materiale scocca` · `ID scheda`

Questa è la sezione che ti serve per l'analisi: mostra i valori istantanei.

---

## 4. Parametri — generali e timer

| Parametro | Default | Unità |
|---|---|---|
| Timer | 15 | — |
| Delta S. | 70 | °C |
| T.Start | 60 | °C |
| T.Stop | 320 | °C |
| T.max E. | 3000 | kg |
| Serv.CAT | 1000 | kg |
| Serv.UTE | — | kg |
| Pelett KG/CAT | — | kg |
| Pelett KG/UTE | — | kg |
| Start AC N° | — | n° |
| Blackout nc | — | n° |
| Time Go P1 | 20 | h |
| Time Go P2 | 20 | h |
| Time Go P3 | 15 | h |
| Time Go P4 | 15 | h |
| Time Go P5 | 10 | h |
| Time Go C1 | 15 | h |
| Clock CLR Time | 15 | h |
| 1 Wash Time | 10 | s |
| 2 Wash Time | 30 | s |
| 3 Wash Time | 30 | s |
| 4 Wash Time | 30 | s |
| 5 Wash Time | 30 | s |
| Pulse times 1 | 40* | s |
| Pulse times 2 | 60* | s |
| Pulse times 3 | 60* | s |
| Pulse times 4 | 60* | s |
| Pulse times 5 | 120* | s |
| ADJ.TC | 0 | °C |
| ADJ.TM | 0 | °C |
| ADJ.PASC | 0 | Pa |
| ADJ.TCON | 0 | °C |
| Door open | 90 | % |
| Door Timer | OFF | s |
| Load Pel | 45 | s |
| AC Final Wash | 60 | s |
| RGS.RIVA | ON | — |
| Time Fan OFF | 15 | min |
| Delta P2 | 2 | °C |
| Delta P3 | 2 | °C |
| Delta P4 | 2 | °C |
| Delta P5 | 2 | °C |
| STOP ECO.T. | OFF | — |
| TIME OUT ECO | 30 | s |
| START PUMP | 40 | °C |
| STOP PUMP | 38 | °C |
| PUMP SET | start °C | °C |

---

## 5. Parametri — aria (giri ventola fumi, g/s)

| Parametro | Default |
|---|---|
| Air P1 | 28 |
| Air P2 | 25 |
| Air P3 | 31 |
| Air P4 | 35 |
| Air P5 | 25 |
| F.Smoke OFF | 35 |
| Air AC | 30 |
| Air AR | 32 |
| Air 1Low | 23 |
| Air 2Low | 25 |
| Air 3Low | 29 |
| Air 4Low | 32 |
| Air 5Low | 36 |
| Air 1 High | 28 |
| Air 2 High | 31 |
| Air 3 High | 35 |
| Air 4 High | 40 |
| Air 5 High | 44 |

Questi sono **i giri dell'estrattore fumi** — cioè la variabile che governa
la portata d'aria. È il cuore del sistema Leonardo.

---

## 6. Parametri — pellet (%)

| Parametro | Default |
|---|---|
| Pellet AC | 38 |
| Pellet AR | 90 |
| Pellet PW | 20 |
| Pellet P1 | 30 |
| Pellet P2 | 55 |
| Pellet P3 | 18 |
| Pellet P4 | 31 |
| Pellet P5 | 44 |
| Pellet P1L | 57 |
| Pellet P2L | 70 |
| Pellet P3L | 15 |
| Pellet P4L | 26 |
| Pellet P5L | 37 |
| Pellet P1H | 48 |
| Pellet P2H | 60 |
| Pellet P3H | 22 |
| Pellet P4H | 32 |
| Pellet P5H | 48 |
| Codela 1 MAX | 70 |
| Codela 2 MAX | 85 |

Le terne `P` / `L` / `H` sono il minimo, il nominale e il massimo usati
dall'**autoregolazione**: il firmware si muove tra L e H in base alle
temperature obiettivo.

---

## 7. Parametri — pressione (Pascal)

| Parametro | Default | Unità |
|---|---|---|
| PASCAL P1 | 80 | pascal |
| PASCAL P2 | 100 | pascal |
| PASCAL P3 | 120 | pascal |
| PASCAL P4 | 140 | pascal |
| PASCAL P5 | ~160 | pascal |
| PASCAL caldo | 40 | (da verificare) |
| AC_min_Pa | 230 | Pa |
| AC_max_Pa | 350 | Pa |

`AC_min_Pa` / `AC_max_Pa` sono la finestra di pressione ammessa in
accensione: fuori da quella finestra scatta l'allarme flusso aria.

---

## 8. Parametri — regolazione e diagnostica

| Parametro | Default | Unità |
|---|---|---|
| Temp Test 1 | 110 | °C |
| Temp Test 2 | 150 | °C |
| Temp Test 3 | 150 | °C |
| Temp Test 4 | 175 | °C |
| Temp Test 5 | 210 | °C |
| Temp Auto reg | ON | — |
| Time Reg. | 60 | s |

---

## 9. Parametri — idraulica e ausiliari

| Parametro | Default | Unità |
|---|---|---|
| Tm > Tb | 10 | °C |
| T.MAX H2O | 90 | °C |
| CO CLIMA DELTA | 2 | °C |
| Comfort clima | ON | — |
| Priority Pb | OFF | — |
| BOILER | ABSENT | — |
| BLACKOUT | DELAY | — |
| LOAD2°C T.MAX | 85 | °C |
| LOAD2°C TIME | 60 | s |
| WARMUP TIME | 10 | min |
| TIME UP POWER | 30 | s |
| TIME DN POWER | 30 | s |
| COCLEA2 WORK | 100 | % |
| BUZZER | ON | — |
| Corrente min. | 50 | enumerico |
| Corrente max. | 400 | enumerico |
| Eventi cor. | OFF | n° |
| Brake time | 7 | enumerico |
| EART QUAKE | Off | — |
| QUAKE TIME | 8 | s |
| Priority AUX | OFF | — |
| BKT MODE | STOP | — |

`Corrente min/max` ed `Eventi cor.` sono la protezione del motoriduttore:
misurano l'assorbimento della coclea e bloccano se esce dalla finestra
(da qui gli allarmi `FERMO T/G COCLEA`).

---

## 10. Cosa ci serve per il progetto

### Per leggere i dati
La sezione **Visualizzazione** del menu `-13` dà già: temperatura fumi,
temperature sonde, **PASCAL**, `T.BOARD`, verifica valori. È il nostro
"dataset manuale" di riferimento: annotiamo quei numeri mentre la caldaia
lavora, e poi li confrontiamo con quelli letti dalla 485.

### Per capire la combustione
Il modello è chiaro ed è tutto qui:

```
portata aria  →  Air P1..P5 (giri estrattore) + PASCAL P1..P5
combustibile  →  Pellet P1..P5 (L/H per l'autoregolazione)
verifica      →  Temp Test 1..5 + T.Stop + AC_min/max_Pa
```

Con questi tre blocchi si spiega **tutto** il comportamento della caldaia.

### Per la 485
Lo schema conferma che **`RS485` è un connettore separato** dal `CONSOLLE`.
Nella tabella parametri **non c'è nessuna voce Modbus / indirizzo / baud**,
quindi: o è a configurazione fissa, o il bus serve a un altro dispositivo
(Domoklima / consolle esterna).

**Prossimo passo invariato: la scansione con l'ESP32.**

---

## 11. Cosa manca ancora

- il **codice documento** del manuale (non compare in queste 5 pagine:
  serve il piè di pagina o l'ultima pagina)
- le pagine con la **descrizione estesa** di ogni parametro (probabilmente
  è la colonna che nelle foto risulta sfalsata)
- eventuale pagina **"descrizione menu"** con la mappa delle voci

---

## 12. Valori reali letti dal pannello (video 28/12/2026)

Fonte più affidabile della tabella qui sopra (che veniva da trascrizione a
vista). Trascrizione completa in `docs/video-pannello-2026-12-28.md`.

| Parametro | Valore reale | Default foglio | Note |
|---|---|---|---|
| TempTest 1 | 110 °C | 110 | |
| TempTest 2 | (non visto) | 150 | da manuale |
| TempTest 3 | 150 °C | 150 | |
| TempTest 4 | (non visto) | 175 | da manuale |
| TempTest 5 | 210 °C | 210 | |
| Time Reg. | 60 s | 60 | |
| Air AR | 32 g/s | 32 | |
| Air P1 | 25 g/s | 28 | |
| Air P2 | 28 g/s | 25 | scambiati vs foglio? |
| Air P3 | 31 g/s | 31 | |
| Air P4 | 35 g/s | 35 | |
| Air P5 | 38 g/s | 25 | diverso |
| Air 3Low | 29 g/s | 29 | |
| Air 5Low | 36 g/s | 36 | |
| Air 3High | 35 g/s | 35 | |
| Air 5High | 44 g/s | 44 | |
| F.smoke OFF | 90' | 35 | diverso |
| Pellet AC | 20 % | 38 | diverso |
| Pellet PW | 59 % | 20 | diverso |
| Pellet P3 | 44 % | 18 | diverso |
| Pellet P5 | 70 % | 44 | diverso |
| Pellet P2L | 26 % | 70 | diverso |
| Pellet P4L | 48 % | 26 | diverso |
| Pellet P1H | 22 % | 48 | diverso |
| Pellet P3H | 48 % | 22 | diverso |
| Pellet AR | 88 % | 90 | |
| PASCAL P2 | 100 Pa | 100 | |
| PASCAL P5 | 160 Pa | ~160 | |
| PASCAL CLOCK | 40 | 40 | |
| AC_min_Pa | 230 Pa | 230 | |
| AC_max_Pa | 330 Pa | 350 | diverso |
| Timer | OFF | — | |
| T.max E. (T.Stop) | 320 °C | 320 | |
| Serv.UTE | 1000 Kg | 1000 | |
| Pell. Kg CAT | 1884 | — | contatore |
| Pell. Kg UTE | 0 | — | contatore |
| Start AC N° | 703 | — | accensioni |
| Time Go P1 | 143 | 20 h | diverso (ore?) |
| Time Go P3 | 100 | 15 h | diverso (ore?) |
| Code CLR Time | 0 | — | |
| 2 Wash Timer | 20 s | 30 s | |
| 3 Wash Timer | 15' | 30 s | |
| 4 Wash Time | 15 s | 30 s | |
| 5 Wash Time | 10 s | 30 s | |
| Plus 1..5 time | 40/60/80/100/120 s | 40/60/60/60/120 | Pulse times |
| Plus 5 timer | 30 | — | |
| ADJ TC/TB/TM | 0 °C | 0 | |
| ADJ PASC | 0 Pa | 0 | |
| ADJ TCON | 0.0 °C | 0 | |
| Door Timer | OFF | OFF | |
| AC Final Wash | 60 s | 60 | |
| Delta P2 | 2.0 °C | 2 | |
| Delta P4 | 2.0 °C | 2 | |
| TIMEOUT ECO | 30 s | 30 | |
| STOP PUMP | 38 °C | 38 | |
| T. MAX H2O | 90 °C | 90 | |
| Comfort Clim. | ON | ON | |
| Priority Pb | OFF | — | |
| **BOILER** | **PRESENT** | ABSENT | con `Tb --.-` (sonda assente) |
| BLACKOUT | DELAY | DELAY | |
| LOAD 2°C MAX | 85 | 85 | |
| LOAD 2°C TIME | 60 s | 60 | |
| WARMUP TIME | 10' | 10 min | |
| TIME UP Power | 30 s | 30 | |
| TIME DW Power | 30 s | 30 | |
| COCLEA 2 WORK | 100 % | 100 | |
| BUZZER | ON | ON | |
| Corrente Min | 50 | 50 | |
| Corrente Max | 400 | 400 | |
| Eventi Cor. | OFF | OFF | |
| Brake Time | 13 | 7 | diverso |
| EARTH QUAKE | OFF | Off | |
| QUAKE TIME | 8 s | 8 | |
| ENCODER CL1 | ON | — | |
| Priority AUX | ON | OFF | diverso |
| BKT MODE | STOP | STOP | |

### Letture live (stesse schermate, pagina dinamica)

- `Tb --.-°C` / `Tc 53°C` → uscita `Tc 51°C`
- `Tm 64°C` / `Set 65°C`
- `TERMOST.` / `STATO ON`
- `Kg 99.` riserva pellet
- `C1 09` / `C2 1929` ; `temp C2 33.6°` ; `T.BOARD 26°C`
- `Cor. 12` / `Err. 11` ; `GSM L: 0` / `GSM Q: 0`
- Pagina live: 0→20 g/s (fumi 2→16 °C, Tm 62.2→61.6) a inizio video;
  30→36 g/s (fumi 137 °C, Tm 53.2) a fine video → accensione catturata.

**Voci non decifrate**: `1 / 44 60245`, la pagina tra `Timer OFF` e `T.max E.`,
`C1/C2`, `Cor./Err.`.
