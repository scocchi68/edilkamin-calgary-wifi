# Video pannello frontale — 28/12/2026

Trascrizione delle schermate lette dal filmato `20261228_174344.mp4` (3:23,
pannello frontale Calgary, due display verdi). Estratti 81 fotogrammi (1 ogni
2,5 s) + finestre a 2 fps con ritagli HD dai fotogrammi sorgente.

## File

Tutto in `docs/video-2026-12-28/` (il video originale `.mp4`, ~617 MB, **non è nel repo**):

- `20261228_174344.mp4` — video originale (escluso dal repo)
- `01_…jpg` … `17_…jpg` — schermate chiave estratte (principale, Tm/Set,
  termostato, password, pagina live, C1/C2, Temp C2, T.BOARD, Cor/Err,
  Air P2, Pellet P3, TempTest 1, AC max, BOILER PRESENT, WARMUP TIME,
  Brake Time, uscita)
- `mappa_01.jpg` … `mappa_09.jpg` — contatto delle 81 schermate del video
  (una ogni 2,5 s), con etichetta fotogramma/tempo
- `trascrizione.md` — copia di questo documento

> Nota: l'audio del video non è stato trascritto. Alcune etichette sono state
> lette su fotogrammi "puliti" perché il display è multiplexato (fotogrammi a
> metà refresh mostrano caratteri fantasma).

## Schermate normali (fuori menu)

| Schermata | Lettura |
|---|---|
| `Tb --.-°C` / `Tc 53°C` | sonda boiler/puffer assente (trattini), temperatura caldaia 53 °C |
| `SER…H001` / `17:42` | etichetta poco leggibile, orologio 17:42 |
| `Tm 64°C` / `Set 65°C` | mandata 64 °C, set 65 °C |
| `TERMOST.` / `STATO ON` | termostato esterno ON |
| `Kg 99.` / `17 42` | riserva pellet 99 kg |
| `SETTAGGI` → `Pass=0 → -6 → -11 → -13` | conferma password menu -13 |

Alla fine del video (uscita dal menu) schermata normale con `Tb --.-` / `Tc 51°C`.

## Rotazione valori (menu -13 → visualizzazione)

| # | Display | Valore osservato |
|---|---|---|
| 1 | `X g/s  Y` / `Tm Z°` (live) | 0→5→10→16→20 g/s, Y 2→10→16, Tm 62.2→61.6 °C; alla fine 30→31→36 g/s con Y=137, Tm 53.2 °C |
| 2 | `C1 09` / `C2 1929` | stabile per tutto il video |
| 3 | `temp C2` | 33.6 °C |
| 4 | `GSM L: 0` / `GSM Q: 0` | modulo GSM assente |
| 5 | `T.BOARD` | 26 °C |
| 6 | `Cor. 12` / `Err. 11` | contatori (probabili correzioni/errori) |
| 7 | `1` / `44 60245` | da chiarire |
| 8 | `Id Scheda` | vuoto |
| 9 | `Air AR` | 32 g/s |
| 10 | `Air P1` | 25 g/s |
| 11 | `Air P2` | 28 g/s |
| 12 | `Air P3` | 31 g/s |
| 13 | `Air P4` | 35 g/s |
| 14 | `Air P5` | 38 g/s |
| 15 | `F.smoke OFF` | 90' min |
| 16 | `Pellet AC` | 20 % |
| 17 | `Pellet PW` | 59 % |
| 18 | `Pellet P3` | 44 % |
| 19 | `Pellet P5` | 70 % |
| 20 | `Pellet P2L` | 26 % |
| 21 | `Pellet P4L` | 48 % |
| 22 | `Pellet P1H` | 22 % |
| 23 | `Pellet P3H` | 48 % |
| 24 | `Pellet AR` | 88 % |
| 25 | `TempTest 1` | 110 °C |
| 26 | `TempTest 3` | 150 °C |
| 27 | `TempTest 5` | 210 °C |
| 28 | `Time Reg.` | 60 s |
| 29 | `Air 3Low` (A3L) | 29 g/s |
| 30 | `Air 5Low` (A5L) | 36 g/s |
| 31 | `Air 3 High` (A3H) | 35 g/s |
| 32 | `Air 5 High` (A5H) | 44 g/s |
| 33 | `Pascal P2` | 100 Pa |
| 34 | `Pascal P5` | 160 Pa |
| 35 | `PASCAL CLOCK` | 40 |
| 36 | `AC min.` | Pa 230 |
| 37 | `AC max.` | Pa 330 |
| 38 | `Timer` | OFF |
| 39 | `… 5.` / `0…FC` | pagina illeggibile (tra Timer OFF e T.max E.) |
| 40 | `T.max E.` | 320 °C |
| 41 | `Serv.UTE` | 1000 Kg |
| 42 | `Pell. Kg CAT` | 1884 |
| 43 | `Pell. Kg UTE` | 0 |
| 44 | `Start AC N°` | 703 |
| 45 | `Time Go P1` | 143 |
| 46 | `Time Go P3` | 100 |
| 47 | `Code CLR Time` | 0 |
| 48 | `2 Wash Timer` | 20 s |
| 49 | `3 Wash Timer` | 15' |
| 50 | `4 Wash Time` | 15 s |
| 51 | `5 Wash Time` | 10 s |
| 52 | `Plus 5 timer` | 30 |
| 53 | `Plus 1 time` | 40 s |
| 54 | `Plus 2 time` | 60 s |
| 55 | `Plus 3 time` | 80 s |
| 56 | `Plus 4 time` | 100 s |
| 57 | `Plus 5 time` | 120 s |
| 58 | `ADJ TC` | 0 °C |
| 59 | `ADJ TB` | 0 °C |
| 60 | `ADJ TM` | 0 °C |
| 61 | `ADJ PASC` | 0 Pa |
| 62 | `ADJ TCON` | 0.0 °C |
| 63 | `DOOR TIMEROFF` | — |
| 64 | `AC Final Wash` | 60 |
| 65 | `Delta P2` | 2.0 °C |
| 66 | `Delta P4` | 2.0 °C |
| 67 | `TIMEOUT ECO` | 30 s |
| 68 | `STOP PUMP` | 38 °C |
| 69 | `T. MAX H2O` | 90 °C |
| 70 | `Comfort Clim.` | ON |
| 71 | `Priority Pb` | OFF |
| 72 | `BOILER` | **PRESENT** |
| 73 | `BLACKOUT` | DELAY |
| 74 | `LOAD 2°C MAX` | 85 |
| 75 | `LOAD 2°C TIME` | 60 |
| 76 | `WARMUP TIME` | 10' |
| 77 | `TIME UP Power` | 30 s |
| 78 | `TIME DW Power` | 30 s |
| 79 | `COCLEA 2 WORK` | 100 % |
| 80 | `BUZZER` | ON |
| 81 | `Corrente Min` | 50 |
| 82 | `Corrente Max` | 400 |
| 83 | `Eventi Cor.` | OFF |
| 84 | `Brake Time` | 13 |
| 85 | `EARTH QUAKE` | OFF |
| 86 | `QUAKE TIME` | 8 s |
| 87 | `ENCODER CL1` | ON |
| 88 | `Priority AUX` | ON |
| 89 | `BKT MODE` | STOP |
| — | di nuovo pagina live + ciclo | |

## Confronto con i default di `parametri-calgary.md`

- **Coerenti**: TempTest 1/3/5 (110/150/210), Time Reg 60, PASCAL P2 100,
  P5 160, PASCAL CLOCK 40, AC min 230, T.max E. 320, T.MAX H2O 90,
  STOP PUMP 38, Delta P2/P4 2.0, TIMEOUT ECO 30, Comfort Clim. ON,
  BLACKOUT DELAY, LOAD2°C MAX 85, LOAD2°C TIME 60, WARMUP TIME 10',
  TIME UP/DN POWER 30 s, COCLEA2 WORK 100%, BUZZER ON, Corrente Min 50,
  Corrente Max 400, Eventi Cor. OFF, QUAKE TIME 8 s, Priority AUX ON?
  (doc: default OFF), Air AR 32, Air 3Low 29, 5Low 36, 3High 35, 5High 44.
- **Diversi dai default trascritti**: Pellet AC 20 (38), PW 59 (20), P3 44 (18),
  P5 70 (44), P2L 26 (70), P4L 48 (26), P1H 22 (48), P3H 48 (22), AR 88 (90);
  Air P1 25 (28), P2 28 (25), P5 38 (25); F.smoke OFF 90' (35);
  AC max 330 (350); Brake Time 13 (7); Serv.UTE 1000 (Serv.CAT 1000).
- Alcuni valori "diversi" coincidono con default del foglio spostati di una
  riga → probabile sfalsamento nella trascrizione cartacea (vedi avvertenza
  in `parametri-calgary.md`). Il video è la fonte più affidabile nome→valore.
- **BOILER = PRESENT** con `Tb --.-` (sonda assente): coerente col fatto che la
  funzione è abilitata ma la sonda boiler/puffer non è collegata.
