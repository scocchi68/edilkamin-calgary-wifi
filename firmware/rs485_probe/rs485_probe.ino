/*
 * =====================================================================
 *  Calgary — RS485/TTL probe (protocollo Omnicard)
 *  ---------------------------------------------------------------------
 *  Espone una piccola API HTTP per inviare frame sulla seriale RS485
 *  (9600 8N1, TX=17, RX=18) e leggere il log di ricezione.
 *  WiFi: credenziali salvate dalla dashboard (prefs "calgary").
 *
 *  API:
 *    GET /api/status
 *    GET /api/send?t=<urlencoded ASCII>[&de=1]
 *    GET /api/sendhex?h=<hex bytes>[&de=1]
 *    GET /api/log            -> eventi {t, dir, hex, ascii}
 *    GET /api/clear
 *    POST /update (multipart) aggiornamento firmware
 * =====================================================================
 */

#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>
#include <ArduinoOTA.h>
#include <Update.h>

#define FW_VERSION __DATE__ " " __TIME__

const char* AP_SSID = "Calgary-485";
const char* AP_PASS = "calgary485";

#define PIN_TX 17
#define PIN_RX 18
#define PIN_DE 4
#define RS_BAUD 9600

WebServer server(80);
Preferences prefs;
String wifiSsid, wifiPass;
HardwareSerial RS(1);

// ------------------------- log eventi --------------------------------
#define EV_MAX 160
#define EV_LEN 200
struct Ev {
  uint32_t ms;
  uint8_t dir;          // 0 = tx, 1 = rx
  uint16_t len;
  uint8_t data[EV_LEN];
};
Ev evs[EV_MAX];
uint16_t evHead = 0, evCount = 0;

void evAdd(uint8_t dir, const uint8_t* d, uint16_t n) {
  if (n > EV_LEN) n = EV_LEN;
  Ev& e = evs[evHead];
  e.ms = millis();
  e.dir = dir;
  e.len = n;
  memcpy(e.data, d, n);
  evHead = (evHead + 1) % EV_MAX;
  if (evCount < EV_MAX) evCount++;
}

// ------------------------- TX ----------------------------------------
void rsSend(const uint8_t* d, size_t n, bool useDe) {
  if (useDe) { digitalWrite(PIN_DE, HIGH); delay(1); }
  RS.write(d, n);
  RS.flush();
  if (useDe) { delay(1); digitalWrite(PIN_DE, LOW); }
  evAdd(0, d, (uint16_t)n);
  Serial.printf("[TX %u] ", (unsigned)n);
  for (size_t i = 0; i < n; i++) Serial.printf("%02X ", d[i]);
  Serial.println();
}

// ------------------------- RX loop -----------------------------------
char rxAcc[EV_LEN];
uint16_t rxLen = 0;
uint32_t rxLast = 0;

void pollRx() {
  while (RS.available()) {
    int c = RS.read();
    if (c < 0) break;
    if (rxLen < EV_LEN) rxAcc[rxLen++] = (char)c;
    rxLast = millis();
  }
  if (rxLen > 0 && (millis() - rxLast) > 15) {
    evAdd(1, (const uint8_t*)rxAcc, rxLen);
    Serial.printf("[RX %u] ", (unsigned)rxLen);
    for (uint16_t i = 0; i < rxLen; i++) Serial.printf("%02X ", (uint8_t)rxAcc[i]);
    Serial.println();
    rxLen = 0;
  }
}

// ------------------------- API ---------------------------------------
void handleStatus() {
  String j = "{";
  j += "\"ip\":\"" + (WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString() : WiFi.softAPIP().toString()) + "\",";
  j += "\"sta\":" + String(WiFi.status() == WL_CONNECTED ? 1 : 0) + ",";
  j += "\"ssid\":\"" + wifiSsid + "\",";
  j += "\"rssi\":" + String(WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0) + ",";
  j += "\"baud\":" + String(RS_BAUD) + ",";
  j += "\"fw\":\"" + String(FW_VERSION) + "\"";
  j += "}";
  server.send(200, "application/json", j);
}

void handleSend() {
  String t = server.arg("t");
  bool de = server.hasArg("de") && server.arg("de") != "0";
  rsSend((const uint8_t*)t.c_str(), t.length(), de);
  server.send(200, "application/json", "{\"ok\":1,\"sent\":" + String(t.length()) + "}");
}

static int hexVal(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

void handleSendHex() {
  String h = server.arg("h");
  bool de = server.hasArg("de") && server.arg("de") != "0";
  uint8_t buf[128];
  size_t n = 0;
  for (size_t i = 0; i + 1 < h.length() && n < sizeof(buf); i += 2) {
    int a = hexVal(h.charAt(i)), b = hexVal(h.charAt(i + 1));
    if (a < 0 || b < 0) break;
    buf[n++] = (uint8_t)((a << 4) | b);
  }
  if (n) rsSend(buf, n, de);
  server.send(200, "application/json", "{\"ok\":1,\"sent\":" + String(n) + "}");
}

void handleLog() {
  String j = "[";
  uint16_t start = (evCount < EV_MAX) ? 0 : evHead;
  bool first = true;
  for (uint16_t k = 0; k < evCount; k++) {
    Ev& e = evs[(start + k) % EV_MAX];
    if (!first) j += ",";
    first = false;
    j += "{\"t\":" + String(e.ms) + ",\"dir\":\"" + (e.dir ? "rx" : "tx") + "\",\"hex\":\"";
    for (uint16_t i = 0; i < e.len; i++) {
      char b[3]; snprintf(b, sizeof(b), "%02X", e.data[i]); j += b;
    }
    j += "\",\"ascii\":\"";
    for (uint16_t i = 0; i < e.len; i++) {
      uint8_t c = e.data[i];
      if (c == '\\' || c == '"') { j += '\\'; j += (char)c; }
      else if (c >= 32 && c < 127) j += (char)c;
      else { char b[5]; snprintf(b, sizeof(b), "\\x%02X", c); j += b; }
    }
    j += "\"}";
  }
  j += "]";
  server.send(200, "application/json", j);
}

void handleClear() {
  evHead = 0; evCount = 0;
  server.send(200, "application/json", "{\"ok\":1}");
}

void handleRoot() {
  server.send(200, "text/html",
    "<meta charset=utf-8><title>Calgary probe</title>"
    "<body style='font:13px monospace;background:#111;color:#ddd'>"
    "<h3>Calgary RS485 probe</h3>"
    "<p>GET /api/status | /api/log | /api/send?t=... | /api/sendhex?h=...</p>"
    "<div id=log></div>"
    "<script>async function p(){let j=await (await fetch('/api/log')).json();"
    "document.getElementById('log').textContent=j.map(e=>e.t+' '+e.dir+' '+e.hex+'  '+e.ascii).join('\\n');}"
    "setInterval(p,1500);p();</script>");
}

void handleWifi() {
  if (server.hasArg("ssid")) wifiSsid = server.arg("ssid");
  if (server.hasArg("pass")) wifiPass = server.arg("pass");
  prefs.begin("calgary", false);
  prefs.putString("ssid", wifiSsid);
  prefs.putString("pass", wifiPass);
  prefs.end();
  WiFi.disconnect(true, false);
  delay(300);
  if (wifiSsid.length() > 0) WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());
  server.send(200, "application/json", "{\"ok\":1}");
}

void handleUpdateUpload() {
  HTTPUpload& up = server.upload();
  if (up.status == UPLOAD_FILE_START)      Update.begin(UPDATE_SIZE_UNKNOWN);
  else if (up.status == UPLOAD_FILE_WRITE) Update.write(up.buf, up.currentSize);
  else if (up.status == UPLOAD_FILE_END)   Update.end(true);
}

void handleUpdateDone() {
  bool ok = !Update.hasError();
  server.send(200, "text/html",
    ok ? "<meta charset=utf-8><body><h3>OK</h3><meta http-equiv=refresh content='10;url=/'>"
       : "<meta charset=utf-8><body><h3>Errore aggiornamento</h3>");
  if (ok) { delay(700); ESP.restart(); }
}

// ---------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("\nCalgary rs485 probe");
  pinMode(PIN_DE, OUTPUT);
  digitalWrite(PIN_DE, LOW);
  RS.begin(RS_BAUD, SERIAL_8N1, PIN_RX, PIN_TX);

  prefs.begin("calgary", true);
  wifiSsid = prefs.getString("ssid", "");
  wifiPass = prefs.getString("pass", "");
  prefs.end();

  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP(AP_SSID, AP_PASS);
  if (wifiSsid.length() > 0) {
    WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());
    uint32_t t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) delay(400);
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("IP: "); Serial.println(WiFi.localIP());
    Serial.printf("RSSI: %d dBm\n", WiFi.RSSI());
  } else Serial.println("WiFi non connesso");

  server.on("/", handleRoot);
  server.on("/api/status", handleStatus);
  server.on("/api/send", handleSend);
  server.on("/api/sendhex", handleSendHex);
  server.on("/api/log", handleLog);
  server.on("/api/clear", handleClear);
  server.on("/api/wifi", handleWifi);
  server.on("/update", HTTP_POST, handleUpdateDone, handleUpdateUpload);
  server.begin();

  ArduinoOTA.setHostname("calgary");
  ArduinoOTA.setPassword("calgary");
  ArduinoOTA.begin();
}

void loop() {
  server.handleClient();
  ArduinoOTA.handle();
  pollRx();
}
