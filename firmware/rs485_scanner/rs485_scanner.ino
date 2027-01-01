/*
 * =====================================================================
 *  Edilkamin Calgary (LX-64) — ESP32-S3 + MAX3485
 *  Scanner RS485 + dump registri + web, senza PC e senza dongle
 * =====================================================================
 *
 *  Cosa fa
 *  -------
 *  1) si collega al WiFi
 *  2) scansiona da solo baud / parità / slave 1..32 sulla porta 485
 *     (stampa tutto anche sul monitor seriale USB: il WiFi NON serve
 *      per la scoperta)
 *  3) salva in NVS la prima configurazione che risponde
 *  4) espone una pagina web con i risultati e il dump dei registri
 *
 *  COLLEGAMENTO (MAX3485 — ha DE/RE)
 *  ---------------------------------
 *     ESP32-S3 3V3  -> VCC
 *     ESP32-S3 GND  -> GND
 *     GPIO 17       -> DI   (TX verso il transceiver)
 *     GPIO 18       -> RO   (RX dal transceiver)
 *     GPIO 4        -> DE + RE (ponticellati insieme)
 *     A / B         -> morsetto 485 della caldaia
 *
 *  Con un MAX13487E (auto-direzione) metti HAS_DE 0 e ignori DE.
 *
 *  IDE: scheda "ESP32S3 Dev Module", USB CDC On Boot = Enabled
 * =====================================================================
 */

#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>

// ------------------------- da modificare ----------------------------
const char* WIFI_SSID = "LA_TUA_RETE";
const char* WIFI_PASS = "LA_TUA_PASSWORD";

#define PIN_TX      17
#define PIN_RX      18
#define PIN_DE      4
#define HAS_DE      0        // 0 = modulo auto-direzione (4 pin) / 1 = DE+RE manuale
#define SLAVE_MAX   32
#define REG_START   1000
// --------------------------------------------------------------------

HardwareSerial RS(1);
WebServer server(80);
Preferences prefs;

struct Hit {
  uint32_t baud;
  char parity;
  uint8_t slave;
  uint8_t func;
  uint16_t reg;
  uint16_t value;
};

Hit hits[8];
int hitCount = 0;
bool scanDone = false;
uint32_t lastScanEnd = 0;

uint32_t curBaud = 19200;
char curParity = 'E';
uint8_t curSlave = 10;

// ---------------------------------------------------------------------
// Modbus
// ---------------------------------------------------------------------

uint16_t crc16(const uint8_t* buf, size_t len) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < len; i++) {
    crc ^= buf[i];
    for (uint8_t b = 0; b < 8; b++)
      crc = (crc & 1) ? (crc >> 1) ^ 0xA001 : (crc >> 1);
  }
  return crc;
}

void setUart(uint32_t baud, char parity, uint8_t stopBits) {
  uint32_t cfg;
  if (parity == 'E') cfg = (stopBits == 2) ? SERIAL_8E2 : SERIAL_8E1;
  else if (parity == 'O') cfg = (stopBits == 2) ? SERIAL_8O2 : SERIAL_8O1;
  else cfg = (stopBits == 2) ? SERIAL_8N2 : SERIAL_8N1;

  RS.end();
  delay(10);
  RS.begin(baud, cfg, PIN_RX, PIN_TX);
  RS.setTimeout(5);
#if HAS_DE
  pinMode(PIN_DE, OUTPUT);
  digitalWrite(PIN_DE, LOW);   // ricezione
#endif
  curBaud = baud;
  curParity = parity;
}

void sendFrame(const uint8_t* data, size_t len) {
#if HAS_DE
  digitalWrite(PIN_DE, HIGH);
  delayMicroseconds(50);
#endif
  RS.write(data, len);
  RS.flush();
#if HAS_DE
  delayMicroseconds(50);
  digitalWrite(PIN_DE, LOW);
#endif
}

// lettura di N registri holding. Ritorna true se la risposta è valida.
bool readHolding(uint8_t slave, uint16_t start, uint8_t count,
                 uint8_t* out, uint16_t timeoutMs) {
  uint8_t req[8];
  req[0] = slave;
  req[1] = 0x03;
  req[2] = start >> 8;
  req[3] = start & 0xFF;
  req[4] = 0;
  req[5] = count;
  uint16_t crc = crc16(req, 6);
  req[6] = crc & 0xFF;
  req[7] = crc >> 8;

  while (RS.available()) RS.read();

  sendFrame(req, 8);

  size_t want = 5 + 2 * count;
  size_t got = 0;
  uint32_t t0 = millis();
  while (got < want && (millis() - t0) < timeoutMs) {
    if (RS.available()) {
      out[got++] = RS.read();
      t0 = millis();
    }
  }

  if (got < 5) return false;
  uint16_t c = crc16(out, got - 2);
  if ((c & 0xFF) != out[got - 2] || (c >> 8) != out[got - 1]) return false;
  if (out[0] != slave) return false;
  if (out[1] & 0x80) {
    Serial.printf("    slave %u risponde con ECCEZIONE 0x%02X\n", slave, out[2]);
    return false;
  }
  return true;
}

// ---------------------------------------------------------------------
// Scansione
// ---------------------------------------------------------------------

uint16_t timeoutFor(uint32_t baud) {
  if (baud <= 1200) return 400;
  if (baud <= 2400) return 250;
  if (baud <= 4800) return 150;
  return 90;
}

void scan() {
  const uint32_t bauds[] = {19200, 9600, 38400, 1200, 2400, 4800};
  const char parities[] = {'E', 'N'};

  Serial.println("\n=== SCANSIONE RS485 ===");

  bool found = false;

  for (uint32_t b : bauds) {
    if (found) break;
    for (char p : parities) {
      if (found) break;

      setUart(b, p, 1);
      Serial.printf("\n--- %lu baud 8%c1 ---\n", (unsigned long)b, p);

      bool any = false;
      for (uint8_t slave = 1; slave <= SLAVE_MAX && !found; slave++) {
        uint8_t resp[16];
        if (readHolding(slave, REG_START, 1, resp, timeoutFor(b))) {
          any = true;
          found = true;
          uint16_t val = (resp[3] << 8) | resp[4];
          Serial.printf("  [OK] slave %u  reg %u = %u\n",
                        slave, REG_START, val);
          if (hitCount < 8) {
            hits[hitCount++] = {b, p, slave, 3, REG_START, val};
          }
        }
        delay(5);
      }
      if (!any) Serial.println("  nessuna risposta");
    }
  }

  if (hitCount > 0) {
    curBaud = hits[0].baud;
    curParity = hits[0].parity;
    curSlave = hits[0].slave;
    prefs.begin("calgary", false);
    prefs.putUInt("baud", curBaud);
    prefs.putChar("parity", curParity);
    prefs.putUChar("slave", curSlave);
    prefs.end();
    Serial.printf("\n=> CONFIGURAZIONE TROVATA: %lu 8%c1 slave %u\n",
                  (unsigned long)curBaud, curParity, curSlave);
  } else {
    Serial.println("\n=> Nessuna risposta.");
    Serial.println("   1. inverti A e B");
    Serial.println("   2. collega il GND");
    Serial.println("   3. verifica che il Modbus sia abilitato nel menu -13");
  }
  scanDone = true;
}

// ---------------------------------------------------------------------
// Web
// ---------------------------------------------------------------------

String html() {
  String s = "<!doctype html><meta charset=utf-8><title>Calgary 485</title>";
  s += "<body style='font-family:system-ui;margin:2rem;max-width:900px'>";
  s += "<h2>Calgary &mdash; RS485</h2>";

  s += "<p>Config attuale: <b>";
  s += String(curBaud) + " 8" + curParity + "1 &middot; slave ";
  s += String(curSlave) + "</b></p>";

  s += "<p>WiFi: <b>" + String(WiFi.RSSI()) + " dBm</b> (";
  s += (WiFi.RSSI() > -60 ? "ottimo" :
        WiFi.RSSI() > -70 ? "buono" :
        WiFi.RSSI() > -80 ? "debole" : "insufficiente");
  s += ")</p>";

  s += "<h3>Risultati scansione</h3>";
  if (hitCount == 0) {
    s += "<p>Nessun dispositivo trovato.</p>";
  } else {
    for (int i = 0; i < hitCount; i++) {
      s += "<div>slave " + String(hits[i].slave) +
           " &middot; " + String(hits[i].baud) + " 8" +
           String(hits[i].parity) + "1 &middot; reg " +
           String(hits[i].reg) + " = " + String(hits[i].value) + "</div>";
    }
  }

  s += "<p><a href='/dump'>Dump registri 1000-1105</a>";
  s += " &middot; <a href='/rescan'>Ripeti scansione</a></p>";
  s += "</body>";
  return s;
}

void handleRoot() { server.send(200, "text/html", html()); }

void handleRescan() {
  hitCount = 0;
  scanDone = false;
  server.send(200, "text/html", "<meta http-equiv=refresh content=3>Scansione avviata...");
}

void handleDump() {
  setUart(curBaud, curParity, 1);

  String s = "<!doctype html><meta charset=utf-8><body style='font-family:monospace'>";
  s += "<h3>Dump slave " + String(curSlave) + "</h3><pre>";

  for (uint16_t base = REG_START; base < REG_START + 106; base += 10) {
    uint8_t resp[32];
    if (readHolding(curSlave, base, 10, resp, 300)) {
      for (uint8_t i = 0; i < 10; i++) {
        uint16_t v = (resp[3 + 2 * i] << 8) | resp[4 + 2 * i];
        s += "reg " + String(base + i) + " = " + String(v) + "\n";
      }
    } else {
      s += "reg " + String(base) + ".. : nessuna risposta\n";
    }
    delay(30);
  }

  s += "</pre><a href='/'>indietro</a></body>";
  server.send(200, "text/html", s);
}

// ---------------------------------------------------------------------

void setup() {
  Serial.begin(115200);
  delay(1500);

  Serial.println("\nEdilkamin Calgary - RS485 scanner");
  Serial.printf("TX=%d RX=%d DE=%d\n", PIN_TX, PIN_RX, PIN_DE);

  prefs.begin("calgary", true);
  curBaud   = prefs.getUInt("baud", 19200);
  curParity = prefs.getChar("parity", 'E');
  curSlave  = prefs.getUChar("slave", 10);
  prefs.end();

  setUart(curBaud, curParity, 1);

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("WiFi");
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 15000) {
    Serial.print(".");
    delay(300);
  }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("IP: ");
    Serial.println(WiFi.localIP());
    Serial.printf("RSSI: %d dBm (%s)\n", WiFi.RSSI(),
                  WiFi.RSSI() > -60 ? "ottimo" :
                  WiFi.RSSI() > -70 ? "buono" :
                  WiFi.RSSI() > -80 ? "debole" : "insufficiente");
  } else {
    Serial.println("WiFi non connesso: la scansione continua comunque");
  }

  server.on("/", handleRoot);
  server.on("/dump", handleDump);
  server.on("/rescan", handleRescan);
  server.begin();
}

void loop() {
  server.handleClient();

  if (!scanDone) {
    scan();
    lastScanEnd = millis();
  } else if (hitCount == 0 && millis() - lastScanEnd > 30000UL) {
    // nessun dispositivo trovato: riprova da solo ogni 30 secondi,
    // così basta sistemare il cablaggio e la risposta arriva da sé
    Serial.println("\n[retry] riprovo la scansione...");
    hitCount = 0;
    scanDone = false;
  }
}
