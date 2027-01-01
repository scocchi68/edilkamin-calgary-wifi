/*
 * =====================================================================
 *  Edilkamin Calgary — Web UI per RS485
 *  ---------------------------------------------------------------------
 *  Pagina web servita dall'ESP32-S3:
 *    - log live di tutto ciò che passa sulla seriale (TX/RX)
 *    - configurazione baud / parità / slave
 *    - invio manuale di frame esadecimali
 *    - probe automatico ripetuto
 *
 *  Se le credenziali WiFi non sono valide, l'ESP32 crea una rete
 *  "Calgary-485" (password: calgary485) e la pagina è su 192.168.4.1
 *
 *  Cablaggio:  VCC->3V3  GND->GND  TXD->GPIO17  RXD->GPIO18
 * =====================================================================
 */

#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>
#include <ArduinoOTA.h>
#include <Update.h>

#define FW_VERSION __DATE__ " " __TIME__

// ---------------------------- da modificare --------------------------
// Lasciare vuoti: il WiFi si configura dalla pagina web (AP Calgary-485)
const char* WIFI_SSID = "";
const char* WIFI_PASS = "";
const char* AP_SSID   = "Calgary-485";
const char* AP_PASS   = "calgary485";
// ---------------------------------------------------------------------

#define PIN_TX 17
#define PIN_RX 18
#define PIN_DE 4
#define HAS_DE 0

#define LOG_MAX 200
#define FRAME_GAP_MS 20

HardwareSerial RS(1);
WebServer server(80);
Preferences prefs;

struct LogEntry {
  uint32_t seq;
  uint32_t t;
  uint8_t dir;      // 0 = info, 1 = RX, 2 = TX
  uint8_t len;
  uint8_t data[24];
};

LogEntry logs[LOG_MAX];
uint32_t seqCounter = 1;

uint32_t baudRate = 19200;
char parityMode = 'E';
uint8_t stopBits = 1;
uint8_t slaveAddr = 10;

String wifiSsid;
String wifiPass;

bool probeOn = false;
uint32_t probeEvery = 2000;
uint8_t probeBuf[16];
uint8_t probeLen = 0;
uint32_t lastProbe = 0;

uint32_t txCount = 0, rxCount = 0;

uint8_t rxBuf[24];
uint8_t rxLen = 0;
uint32_t rxLast = 0;

// ---------------------------------------------------------------------
// UART
// ---------------------------------------------------------------------

void setUart(uint32_t baud, char parity, uint8_t stop) {
  uint32_t cfg;
  if (parity == 'E')      cfg = (stop == 2) ? SERIAL_8E2 : SERIAL_8E1;
  else if (parity == 'O') cfg = (stop == 2) ? SERIAL_8O2 : SERIAL_8O1;
  else                    cfg = (stop == 2) ? SERIAL_8N2 : SERIAL_8N1;
  RS.end();
  delay(5);
  RS.begin(baud, cfg, PIN_RX, PIN_TX);
#if HAS_DE
  pinMode(PIN_DE, OUTPUT);
  digitalWrite(PIN_DE, LOW);
#endif
  baudRate = baud;
  parityMode = parity;
  stopBits = stop;
}

// ---------------------------------------------------------------------
// Log
// ---------------------------------------------------------------------

void logFrame(uint8_t dir, const uint8_t* data, uint8_t len) {
  LogEntry& e = logs[seqCounter % LOG_MAX];
  e.seq = seqCounter++;
  e.t = millis();
  e.dir = dir;
  e.len = len > sizeof(e.data) ? sizeof(e.data) : len;
  memcpy(e.data, data, e.len);
}

void logInfo(const String& s) {
  LogEntry& e = logs[seqCounter % LOG_MAX];
  e.seq = seqCounter++;
  e.t = millis();
  e.dir = 0;
  e.len = s.length() > sizeof(e.data) ? sizeof(e.data) : s.length();
  memcpy(e.data, s.c_str(), e.len);
}

// ---------------------------------------------------------------------
// Invio
// ---------------------------------------------------------------------

void sendBytes(const uint8_t* data, uint8_t len) {
#if HAS_DE
  digitalWrite(PIN_DE, HIGH);
  delayMicroseconds(60);
#endif
  RS.write(data, len);
  RS.flush();
#if HAS_DE
  delayMicroseconds(60);
  digitalWrite(PIN_DE, LOW);
#endif
  logFrame(2, data, len);
  txCount++;
}

uint8_t parseHex(const String& in, uint8_t* out, uint8_t maxLen) {
  uint8_t n = 0;
  int hi = -1;
  for (uint16_t i = 0; i < in.length() && n < maxLen; i++) {
    char c = in[i];
    int v = -1;
    if (c >= '0' && c <= '9') v = c - '0';
    else if (c >= 'a' && c <= 'f') v = c - 'a' + 10;
    else if (c >= 'A' && c <= 'F') v = c - 'A' + 10;
    else continue;
    if (hi < 0) hi = v;
    else { out[n++] = (hi << 4) | v; hi = -1; }
  }
  return n;
}

// ---------------------------------------------------------------------
// Loop seriale
// ---------------------------------------------------------------------

void pollUart() {
  while (RS.available()) {
    uint8_t b = RS.read();
    if (rxLen < sizeof(rxBuf)) rxBuf[rxLen++] = b;
    rxLast = millis();
  }
  if (rxLen > 0 && (millis() - rxLast) > FRAME_GAP_MS) {
    logFrame(1, rxBuf, rxLen);
    rxCount++;
    rxLen = 0;
  }
}

void pollProbe() {
  if (!probeOn || probeLen == 0) return;
  if (millis() - lastProbe < probeEvery) return;
  lastProbe = millis();
  sendBytes(probeBuf, probeLen);
}

// ---------------------------------------------------------------------
// API
// ---------------------------------------------------------------------

void handleStatus() {
  String j = "{";
  j += "\"baud\":" + String(baudRate);
  j += ",\"par\":\"" + String(parityMode) + "\"";
  j += ",\"stop\":" + String(stopBits);
  j += ",\"slave\":" + String(slaveAddr);
  j += ",\"seq\":" + String(seqCounter - 1);
  j += ",\"tx\":" + String(txCount);
  j += ",\"rx\":" + String(rxCount);
  j += ",\"probe\":" + String(probeOn ? 1 : 0);
  j += ",\"sta\":" + String(WiFi.status() == WL_CONNECTED ? 1 : 0);
  j += ",\"ssid\":\"" + wifiSsid + "\"";
  j += ",\"fw\":\"" + String(FW_VERSION) + "\"";
  j += ",\"rssi\":" + String(WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0);
  j += ",\"ip\":\"" + (WiFi.status() == WL_CONNECTED
        ? WiFi.localIP().toString() : WiFi.softAPIP().toString()) + "\"";
  j += "}";
  server.send(200, "application/json", j);
}

void handleLog() {
  uint32_t since = server.hasArg("since")
                   ? strtoul(server.arg("since").c_str(), nullptr, 10) : 0;

  uint32_t last = seqCounter - 1;
  if (since + LOG_MAX < last) since = last - LOG_MAX;
  if (since > last) since = last;

  static const char* HEXC = "0123456789ABCDEF";

  String j = "{\"seq\":" + String(last) + ",\"lines\":[";
  bool first = true;
  uint16_t sent = 0;

  for (uint32_t s = since + 1; s <= last && sent < 60; s++) {
    LogEntry& e = logs[s % LOG_MAX];
    if (e.seq != s) continue;

    if (!first) j += ",";
    first = false;

    j += "{\"s\":" + String(e.seq) + ",\"t\":" + String(e.t) +
         ",\"d\":" + String(e.dir) + ",\"h\":\"";

    if (e.dir == 0) {
      for (uint8_t i = 0; i < e.len; i++) {
        char c = (char)e.data[i];
        if (c == '"' || c == '\\') j += '\\';
        if (c >= 32 && c < 127) j += c;
      }
    } else {
      for (uint8_t i = 0; i < e.len; i++) {
        j += HEXC[e.data[i] >> 4];
        j += HEXC[e.data[i] & 0x0F];
        if (i + 1 < e.len) j += " ";
      }
    }
    j += "\"}";
    sent++;
  }
  j += "]}";
  server.send(200, "application/json", j);
}

void handleCfg() {
  if (server.hasArg("b")) {
    uint32_t b = strtoul(server.arg("b").c_str(), nullptr, 10);
    if (b >= 300 && b <= 250000) baudRate = b;
  }
  if (server.hasArg("p")) {
    char p = server.arg("p")[0];
    if (p == 'E' || p == 'N' || p == 'O') parityMode = p;
  }
  if (server.hasArg("s")) {
    int s = server.arg("s").toInt();
    if (s > 0 && s < 248) slaveAddr = s;
  }
  if (server.hasArg("st")) {
    int st = server.arg("st").toInt();
    if (st == 1 || st == 2) stopBits = st;
  }
  setUart(baudRate, parityMode, stopBits);

  prefs.begin("calgary", false);
  prefs.putUInt("baud", baudRate);
  prefs.putChar("par", parityMode);
  prefs.putUChar("stop", stopBits);
  prefs.putUChar("slave", slaveAddr);
  prefs.end();

  logInfo("cfg " + String(baudRate) + " 8" + String(parityMode) + String(stopBits) +
          " slave " + String(slaveAddr));
  server.send(200, "application/json", "{\"ok\":1}");
}

void handleSend() {
  String h = server.arg("hex");
  h.replace("+", " ");
  uint8_t buf[16];
  uint8_t n = parseHex(h, buf, sizeof(buf));
  if (n > 0) sendBytes(buf, n);
  server.send(200, "application/json", "{\"n\":" + String(n) + "}");
}

void handleProbe() {
  if (server.hasArg("on")) probeOn = server.arg("on").toInt() != 0;
  if (server.hasArg("ms")) {
    uint32_t ms = strtoul(server.arg("ms").c_str(), nullptr, 10);
    if (ms >= 200) probeEvery = ms;
  }
  if (server.hasArg("hex")) {
    String h = server.arg("hex");
    h.replace("+", " ");
    probeLen = parseHex(h, probeBuf, sizeof(probeBuf));
  }
  logInfo(String("probe ") + (probeOn ? "ON" : "OFF"));
  server.send(200, "application/json", "{\"ok\":1}");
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
  if (wifiSsid.length() > 0) {
    WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());
  }
  logInfo("wifi -> " + wifiSsid);
  server.send(200, "application/json", "{\"ok\":1}");
}

// ---------------------------------------------------------------------
// OTA via web
// ---------------------------------------------------------------------

void handleUpdateUpload() {
  HTTPUpload& up = server.upload();
  if (up.status == UPLOAD_FILE_START) {
    Serial.printf("OTA: %s\n", up.filename.c_str());
    if (!Update.begin(UPDATE_SIZE_UNKNOWN)) Update.printError(Serial);
  } else if (up.status == UPLOAD_FILE_WRITE) {
    if (Update.write(up.buf, up.currentSize) != up.currentSize)
      Update.printError(Serial);
  } else if (up.status == UPLOAD_FILE_END) {
    if (Update.end(true)) Serial.printf("OTA ok: %u byte\n", up.totalSize);
    else Update.printError(Serial);
  }
}

void handleUpdateDone() {
  bool ok = !Update.hasError();
  server.send(200, "text/html",
    ok ? "<meta charset=utf-8><body style='font-family:system-ui;background:#0f1216;color:#d7dee8'>"
         "<h3>Firmware aggiornato</h3><p>Riavvio in corso, la pagina torna tra 10 secondi.</p>"
         "<meta http-equiv=refresh content='10;url=/'>"
       : "<meta charset=utf-8><body style='font-family:system-ui;background:#0f1216;color:#d7dee8'>"
         "<h3>Errore aggiornamento</h3><p>Il file non e' un firmware valido.</p><a href='/'>indietro</a>");
  if (ok) {
    delay(700);
    ESP.restart();
  }
}

// ---------------------------------------------------------------------
// Pagina
// ---------------------------------------------------------------------

const char PAGE[] PROGMEM = R"HTML(
<!doctype html><html lang=it><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Calgary 485</title>
<style>
:root{--bg:#0f1216;--panel:#161b22;--line:#242c37;--txt:#d7dee8;--dim:#7d8794;--acc:#4cc2ff;--tx:#ffb454;--rx:#5ce07a}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font:14px/1.45 system-ui,sans-serif}
header{display:flex;gap:14px;align-items:center;padding:12px 16px;background:var(--panel);border-bottom:1px solid var(--line);position:sticky;top:0}
h1{font-size:15px;margin:0;font-weight:600;letter-spacing:.3px}
.badge{font:12px ui-monospace,monospace;color:var(--dim)}
.badge b{color:var(--txt)}
main{padding:16px;display:grid;gap:14px;max-width:1100px;margin:0 auto}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:flex-end}
label{font-size:11px;color:var(--dim);display:block;margin-bottom:4px;text-transform:uppercase;letter-spacing:.5px}
input,select,button{background:#0b0e12;color:var(--txt);border:1px solid var(--line);border-radius:8px;padding:8px 10px;font:13px ui-monospace,monospace}
input:focus,select:focus{outline:1px solid var(--acc)}
button{cursor:pointer}
button.primary{background:var(--acc);color:#04121b;border-color:var(--acc);font-weight:700}
button.on{background:var(--rx);color:#04120a;border-color:var(--rx);font-weight:700}
.grow{flex:1;min-width:180px}
#log{height:360px;overflow:auto;font:12px/1.6 ui-monospace,monospace;background:#080a0d;border-radius:8px;padding:10px;border:1px solid var(--line)}
.ln{white-space:pre-wrap;word-break:break-all}
.tx{color:var(--tx)}.rx{color:var(--rx)}.info{color:var(--dim);font-style:italic}
.time{color:#4d5866}
</style>
<header>
  <h1>Calgary · RS485</h1>
  <span class=badge id=st>...</span>
</header>
<main>
<section class=card>
  <div class=row>
    <div class=grow><label>Rete WiFi (SSID)</label><input id=ssid style="width:100%" placeholder="nome della rete 2.4 GHz"></div>
    <div class=grow><label>Password</label><input id=wpass type=password style="width:100%"></div>
    <button class=primary onclick=setWifi()>Connetti</button>
  </div>
  <div class=badge id=wifist style="margin-top:8px"></div>
</section>

<section class=card>
  <div class=row>
    <div><label>Baud</label>
      <select id=baud>
        <option>1200</option><option>2400</option><option>4800</option>
        <option>9600</option><option selected>19200</option><option>38400</option>
        <option>57600</option><option>115200</option>
      </select></div>
    <div><label>Parità</label>
      <select id=par><option value=E selected>E</option><option value=N>N</option><option value=O>O</option></select></div>
    <div><label>Stop</label>
      <select id=stop><option value=1 selected>1</option><option value=2>2</option></select></div>
    <div><label>Slave</label><input id=slave value=10 size=4></div>
    <button class=primary onclick=applyCfg()>Applica</button>
  </div>
</section>

<section class=card>
  <div class=row style="margin-bottom:10px">
    <div class=grow><label>Invia / probe (hex)</label><input id=hex value="00 21" style="width:100%"></div>
    <div><label>Ogni (ms)</label><input id=pms value=2000 size=6></div>
    <button onclick=sendHex()>Invia</button>
    <button id=pbtn onclick=toggleProbe()>Probe OFF</button>
    <button onclick="document.getElementById('log').innerHTML=''">Pulisci</button>
  </div>
  <div id=log></div>
</section>

<section class=card>
  <form method=POST action=/update enctype=multipart/form-data>
    <label>Aggiornamento firmware (.bin)</label>
    <div class=row>
      <input type=file name=firmware accept=".bin" class=grow>
      <button class=primary type=submit>Carica e riavvia</button>
    </div>
  </form>
  <div class=badge id=fwinfo style="margin-top:8px"></div>
</section>
</main>
<script>
let since=0, follow=true;
const logEl=document.getElementById('log');

logEl.addEventListener('scroll',()=>{
  follow = logEl.scrollTop + logEl.clientHeight >= logEl.scrollHeight - 30;
});

function fmt(t){
  const s=Math.floor(t/1000), m=Math.floor(s/60);
  return (m<10?'0':'')+m+':'+(s%60<10?'0':'')+(s%60);
}

function addLine(l){
  const d=document.createElement('div');
  d.className='ln '+(l.d===2?'tx':l.d===1?'rx':'info');
  const tag=l.d===2?'TX':l.d===1?'RX':'--';
  d.innerHTML='<span class=time>['+fmt(l.t)+']</span> '+tag+' '+(l.h||'');
  logEl.appendChild(d);
  if(logEl.childElementCount>400) logEl.removeChild(logEl.firstChild);
}

async function tick(){
  try{
    const r=await fetch('/api/log?since='+since);
    const j=await r.json();
    for(const l of j.lines) addLine(l);
    since=j.seq;
    if(follow) logEl.scrollTop=logEl.scrollHeight;
  }catch(e){}
}

async function status(){
  try{
    const r=await fetch('/api/status');
    const j=await r.json();
    document.getElementById('st').innerHTML=
      'baud <b>'+j.baud+' 8'+j.par+j.stop+'</b> · slave <b>'+j.slave+'</b> · '+
      'TX <b>'+j.tx+'</b> · RX <b>'+j.rx+'</b> · '+j.rssi+' dBm · '+j.ip;
    document.getElementById('pbtn').className = j.probe?'on':'';
    document.getElementById('pbtn').textContent = j.probe?'Probe ON':'Probe OFF';
    document.getElementById('wifist').innerHTML = j.sta
      ? 'Connesso a <b>'+j.ssid+'</b> · IP <b>'+j.ip+'</b> · '+j.rssi+' dBm'
      : (j.ssid
          ? 'Non connesso a <b>'+j.ssid+'</b> — la rete AP Calgary-485 resta attiva'
          : 'Non configurato — inserisci SSID e password qui sopra');
    document.getElementById('fwinfo').innerHTML =
      'Firmware <b>'+j.fw+'</b> · OTA Arduino: hostname <b>calgary</b>, password <b>calgary</b>';
  }catch(e){}
}

async function setWifi(){
  const s=encodeURIComponent(document.getElementById('ssid').value);
  const p=encodeURIComponent(document.getElementById('wpass').value);
  await fetch('/api/wifi?ssid='+s+'&pass='+p);
  setTimeout(status,1500);
  setTimeout(status,5000);
}

async function applyCfg(){
  const b=document.getElementById('baud').value;
  const p=document.getElementById('par').value;
  const st=document.getElementById('stop').value;
  const s=document.getElementById('slave').value;
  await fetch('/api/cfg?b='+b+'&p='+p+'&st='+st+'&s='+s);
  status();
}

async function sendHex(){
  const h=encodeURIComponent(document.getElementById('hex').value);
  await fetch('/api/send?hex='+h);
}

async function toggleProbe(){
  const on=document.getElementById('pbtn').textContent.includes('OFF')?1:0;
  const h=encodeURIComponent(document.getElementById('hex').value);
  const ms=document.getElementById('pms').value;
  await fetch('/api/probe?on='+on+'&ms='+ms+'&hex='+h);
  status();
}

setInterval(tick,400);
setInterval(status,2000);
status();
</script>
</html>
)HTML";

void handleRoot() {
  server.send_P(200, "text/html", PAGE);
}

// ---------------------------------------------------------------------

void setup() {
  Serial.begin(115200);
  delay(800);
  Serial.println("\nCalgary 485 web UI");

  prefs.begin("calgary", true);
  baudRate   = prefs.getUInt("baud", 19200);
  parityMode = prefs.getChar("par", 'E');
  stopBits   = prefs.getUChar("stop", 1);
  slaveAddr  = prefs.getUChar("slave", 10);
  wifiSsid   = prefs.getString("ssid", WIFI_SSID);
  wifiPass   = prefs.getString("pass", WIFI_PASS);
  prefs.end();

  setUart(baudRate, parityMode, stopBits);

  // L'AP resta sempre attivo: e' la rete di servizio per configurare il WiFi
  // e per raggiungere la pagina anche se la rete di casa non risponde.
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP(AP_SSID, AP_PASS);
  Serial.print("AP: ");  Serial.println(WiFi.softAPIP());

  if (wifiSsid.length() > 0 && wifiSsid != "LA_TUA_RETE") {
    WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());
    Serial.printf("Connessione a %s", wifiSsid.c_str());
    uint32_t t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) {
      Serial.print(".");
      delay(400);
    }
    Serial.println();
    if (WiFi.status() == WL_CONNECTED) {
      Serial.print("IP: ");    Serial.println(WiFi.localIP());
      Serial.printf("RSSI: %d dBm\n", WiFi.RSSI());
    } else {
      Serial.println("WiFi non connesso: usa l'AP per configurare");
    }
  } else {
    Serial.println("WiFi non configurato: apri 192.168.4.1 e inserisci i dati");
  }

  server.on("/", handleRoot);
  server.on("/api/status", handleStatus);
  server.on("/api/log", handleLog);
  server.on("/api/cfg", handleCfg);
  server.on("/api/send", handleSend);
  server.on("/api/probe", handleProbe);
  server.on("/api/wifi", handleWifi);
  server.on("/update", HTTP_POST, handleUpdateDone, handleUpdateUpload);
  server.begin();

  ArduinoOTA.setHostname("calgary");
  ArduinoOTA.setPassword("calgary");
  ArduinoOTA.onStart([]() { logInfo("OTA avviato"); });
  ArduinoOTA.onEnd([]()   { logInfo("OTA completato"); });
  ArduinoOTA.begin();

  logInfo("avvio");
}

void loop() {
  server.handleClient();
  ArduinoOTA.handle();
  pollUart();
  pollProbe();
}
