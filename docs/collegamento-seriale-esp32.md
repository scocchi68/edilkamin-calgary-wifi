# Collegamento ESP32-S3 ↔ presa SERIALE (DB9) — TTL 5 V diretto

Schema: [`schema-esp32-seriale-ttl.png`](schema-esp32-seriale-ttl.png)

```
 ESP32-S3 (USB, WiFi)                      Caldaia - presa SERIALE (DB9)
+----------------------+                  +------------------------------+
| GPIO17 (TX1) o-------|--[ R3 1kΩ ]------|--o pin 1  RxD (ingresso)    |
|                      |                  |                              |
| GPIO18 (RX1) o-------|--+---------------|--[ R1 1kΩ ]--o pin 5  TxD   |
|                      |  |               |                (uscita, 5V) |
|                      | [R2 2kΩ]         |                              |
|                      |  |               |                              |
| GND o----------------|--+---------------|--o pin 6  GND               |
+----------------------+                  +------------------------------+
        R1 = 1 kΩ in serie dal pin 5 (TxD)
        R2 = 2 kΩ dal nodo verso GND   ->  5 V * 2/(1+2) = 3,3 V su GPIO18
        R3 = 1 kΩ in serie (opzionale) sul TX verso il pin 1
```

## Perché così

- Pin scheda (confermati da Dr. ToM/Torsten): **1 = RxD**, **5 = TxD**, **6 = GND**;
  9600 8N1, ASCII. Gli altri pin non sono TX/RX (2 = 5 V fisso, 3 = 1,2 V).
- La seriale è **TTL 5 V single-ended**, non RS-485: niente MAX3485, niente FTDI,
  niente convertitori.
- **GPIO18 non è 5 V tolerant** → partitore R1/R2 (5 V → 3,3 V).
- **GPIO17** esce a 3,3 V: l'ATmega64 a 5 V ha VIH = 0,6·VCC = **3,0 V**, quindi basta.
- **VCC dell'ESP32 non si collega** ai pin della caldaia (solo GND, TX, RX).
  L'ESP32 si alimenta via USB.
- Prima di collegare: tester tra **pin 6 (GND caldaia)** e GND USB/ESP32 → ~0 V.
  Meglio portatile a batteria o USB isolata (la massa scheda è a 230 V non isolata).
- ⚠️ Il vecchio "5‑6 in corto = caldaia ON" **non è un contatto pulito**: il pin 5 è il TxD.

## Firmware e API (già caricato: `firmware/rs485_probe`)

- UART1: TX = GPIO17, RX = GPIO18, 9600 8N1; DE (GPIO4) non usato → `de` omesso/0.
- `GET /api/status`, `GET /api/log`, `GET /api/clear`
- `GET /api/send?t=<ascii urlencoded>` (es. `@Y0000RB07!!`)
- `GET /api/sendhex?h=<hex>` (es. `4045303030305242304521210D` = `@E0000RB0E!!\r`)
- Prova: `@Y0000RB07!!` (lettura data/ora) oppure `@E0000RB0E!!\r` (identità, 14 byte)

## Variante "come Torsten" (se si vuole tenere la 3485)

```
Caldaia 1/5/6 --(TTL)-- [JZK TTL<->RS485] --(A/B)-- [MAX3485] --(TTL)-- ESP32-S3
                          (lato caldaia)              (lato ESP32)
```
Servono **due** convertitori (uno sull'ESP32, uno sulla caldaia), GND in comune,
`de=1` nella chiamata `/api/send`. Più pezzi e più passaggi: preferire lo schema diretto.
