# Protocollo Omnicard 5.2 — ricavato dal reverse di `launchexe.exe`

Fonte: `launchexe.exe` del Programmatore Omnicard 5.2 (722 KB, x86,
LabWindows/CVI), decompilato con Ghidra headless (1257 funzioni).
L'installatore Omnicard è software proprietario Edilkamin e **non è incluso**
in questo repository: va procurato separatamente (manualistica/assistenza).

## Microcontrollore e programmazione

| Scheda | MCU (da stringhe STK500) | Flash |
|---|---|---|
| **LX64** | **ATmega64** | 64 KB (0xF000) |
| LX32 | ATmega32 | 32 KB (0x8000) |
| LX128 | ATmega1280 | 128 KB (0x20000) |
| LX16 | non implementata | — |
| (LX256) | ATmega2560 | 256 KB (0x40000) |

- La programmazione lancia `c:\Programmi\Atmel\AVR Tools\STK500\Stk500.exe -pf -vf -cUSB -dATmegaXX -if<file>`
  (AVR ISP). In alternativa c'è una procedura **XMODEM** via seriale
  (blocchi 128 B: SOH, n, ~n, dati, padding 0x1A, CRC16 o checksum;
  ACK 0x06 / NAK 0x15 / CAN 0x18).
- **Non è STM32**: niente SWD/ST-Link. Per dump firmware servirebbe AVR ISP
  (USBasp/ArduinoISP/STK500) o il bootloader seriale.

## Seriale

- **9600 8N1**, senza handshake (CTS off) — `OpenComConfig(port, 9600, 0, 8, 1, ...)`
- Adattatore USB/RS232 FTDI (da manuale Omnicard).

## Frame di comando (blocchi EEPROM / parametri)

```
'@'  tipo  AAAA  op  'B'  LLLL  [dati hex]  '!' '!'  CR
 0x40 1B    4 char 1B  1B   4 char 2·len B   2B    0x0D
```

- `tipo`: `Y` (orologio/data), `E` (identità/versione/settaggi), `M`, `S`
  (blocchi parametri)
- `AAAA`: indirizzo in hex ASCII maiuscolo, 4 cifre (`%04X`)
- `op`: `R` = lettura, `W` = scrittura
- `'B'` = 0x42 costante (visto in tutte le chiamate)
- `LLLL`: lunghezza in byte, hex ASCII 4 cifre
- se `W`: dati in hex (2 caratteri per byte) prima di `!!`
- `!!\r` termina il frame (`0x21 0x21 0x0D`)

Risposta: inizia con `@`, termina con `CR`. Errore:
`@` + `0x15` (NAK) + codice + `CR`.

Esempi di chiamate viste nel decompilato:
- `('Y', 0, 'W', 'B', 7)` → scrittura orologio: 7 byte =
  anno-2000, mese, giorno, ora, min, sec, giorno-settimana
- `('E', 0, 'R', 'B', 14)` → lettura blocco identità (14 byte, contiene
  versione firmware: `DAT_0046a76b` = versione/100 ecc.)
- `('E', 1, 'W', 'B', 2)`, `('E', 3, 'W', 'B', 2)`, `('E', 0xD, 'W', 'B', 1)`
  → scritture settaggi
- letture/scritture di blocchi fino a 0x80 byte (XMODEM per il firmware)

## Formato verificato sul campo (30/12/2026, Calgary LX64 WRS)

- Richiesta lettura: `@<tipo><addr4>R B<len2>!!\r` (es. `@Y0000RB07!!\r`, `@E0000RB0E!!\r`)
- Risposta: `@<tipo><addr4>W B<len2><dati hex><stato2>\r` — **stato `00` = OK**
  (2 cifre hex DOPO i dati, prima del CR). Es.: `@Y0000WB071A1E0C011F210300\r`.
- Il campo lunghezza è la lunghezza in byte dei dati (2 cifre hex); i dati sono
  in hex ASCII (2 caratteri per byte).
- Blocchi letti con `R`: `E` (memoria parametri/RAM), `Y` (data/ora).
  Tipi `M` e `S` rispondono ma Omnicard 5.2 non li usa.
- **Y**: sottoindirizzi Y00..Y07; i byte sono `YY DD MM hh mm ss dow`
  (anno−2000, **giorno, mese**, ora, min, sec, giorno settimana con 0=dom).
  Esempio reale: `Y07` → `1A 1E 0C 01 28 2A 03` = 30/12/2026 01:40:42 mer.
  (L'esempio di Torsten `1A 01 05 0B 18 24 01` è invece YY MM DD: prima di
  scrivere l'orologio verificare l'ordine sul campo.)
- **E 0000 len 0E** (identità): `4A AD 01 60 04 17 0A 04 61 46 52 6F 01 00`
  - `4A`='J' (magic atteso da Omnicard: se il primo byte non è 'J' il programma
    dice "questa versione non gestisce...").
  - `60`=96 → versione fw 0.96 (Omnicard mostra `versione a76b/100 . a76b%100`).
- Dump E 0x0000-0x0400 in `docs/dump/eeprom_E_0000-0400.bin` (+ `.txt`).

## CRC

Tabella a 256 word a `0x44c014`, `table[1]=0x1021` → **CRC-16/CCITT**
(poly 0x1021, init 0, MSB-first). Usata nei pacchetti XMODEM e nella
verifica della risposta EEPROM (`FUN_00412380`).

## Firmware

- File di collaudo citati: `C:\SOLO_LINX_1\COLLAUDO_LX64.BIN` (non presenti)
- Lettura EEPROM: `Leggi PARAMETRI` → file `.EEP`; scrittura: `Scrivi PARAMETRI`.
- La versione firmware viene mostrata dopo la lettura parametri
  (`versione %d.%d...`).

## Pin della seriale (confermati da Dr. ToM/Torsten, 29/12/2026)

Sulla stufa (connettore 10 pin `CONSOLLE` → 9 fili → presa `SERIALE` DB9):

| Pin | Segnale |
|---|---|
| **1** | **RxD** (ingresso scheda) ← TX dell'adattatore |
| **5** | **TxD** (uscita scheda) → RX dell'adattatore |
| **6** | **GND** |

- 9600 baud, 8N1, tutto in ASCII. Gli altri pin (2, 3, 4, 7, 8, 9) non sono TX/RX.
- Livello TTL 5 V (TxD a riposo = alto). Dr. ToM usa un modulo **JZK TTL↔RS485**
  (Amazon B09VGJCJKQ, 3,3/5 V, auto-flow) per non tenere il livello alto del TxD
  sull'ingresso del suo adattatore RS485; con un FTDI USB-TTL 5 V si collega diretto.
- ⚠️ Il pin 5 è il TxD: il "5-6 in corto = caldaia ON" osservato in prova non è un
  contatto pulito — non va usato come tale.

### Comandi di esempio (da Torsten, verificati sulla sua LX-64-HYDRO)

- Aggiornare l'ora (11:24:36 del 05/01/2026): `@Y0000WB071A01050B182401!!`
  (7 byte: `YY MM DD HH MM SS DOW`, anno = anno−2000)
- Ora a mezzanotte: `@Y0000WB071A010500000001!!`
- Lettura sottoindirizzi RAM (data/ora): `@Y0000RB07!!` (7 byte con i secondi),
  `@Y0000RB06!!` (senza secondi), `@Y0000RB05!!` (senza minuti/secondi),
  `@Y0000RB04!!` (data), `@Y0000RB03!!` (anno/mese/giorno), `@Y0000RB02!!`
  (anno/mese), `@Y0000RB01!!` (anno), `@Y0000RB00!!` (vuoto)
- **ACCESO**: `@E000EWB0101!!` · **SPENTO**: `@E000EWB0100!!`
  (tipo E, indirizzo 000E, W, B, len 01, dato 01/00)

## Tipi aggiuntivi scoperti sul campo (31/12/2026)

Oltre a `E`/`Y` (usati da Omnicard), la scheda risponde a `M`, `S`, `C`, `G`, `I`, `L`, `X`
(le altre lettere ASCII → NAK `@\x15 3 \r`). Sono **viste con offset** sulla stessa immagine
di `E`: `L`=+0x16F, `C`=+0x182, `M`=+0x1B0, `S`=+0x1D9, `G`=−0xC1; `I` è uno stream
sequenziale da 0xFD4F (ignora l'indirizzo); `X` è la EEPROM da 2 KB (specchiata a 0x800).
Vedi `mappa-eeprom.md` § "Nuove memorie e viste". La flash del codice non è leggibile.

## Punti aperti

- Provare il collegamento FTDI sui pin giusti (1=RxD, 5=TxD, 6=GND) e leggere
  i parametri con Omnicard ("Leggi PARAMETRI") o con `tools/omnicard_probe.py`.
- Decompilare le routine che leggono/scrivono i blocchi EEP per la mappa
  completa dei campi.
- Verificare se il bootloader XMODEM risponde anche senza attivazione.
