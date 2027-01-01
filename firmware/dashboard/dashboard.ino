/*
 * =====================================================================
 *  Calgary — Dashboard con SIMULATORE
 *  ---------------------------------------------------------------------
 *  Genera un ciclo di funzionamento realistico (accensione, P1-P5,
 *  spegnimento) e serve una dashboard con grafici.
 *
 *  Quando arriveranno i sensori veri, si sostituisce solo la funzione
 *  updateSim() con la lettura reale: la pagina resta identica.
 *
 *  Pagina: http://<ip>/        API: /api/live  /api/set  /api/status
 *  WiFi: dalla pagina (AP Calgary-485 / calgary485)
 *  OTA: Arduino hostname "calgary", password "calgary", o /update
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

WebServer server(80);
Preferences prefs;

String wifiSsid, wifiPass;

// ------------------------- stato simulato ----------------------------
// Valori allineati a quelli letti sul pannello frontale il 28/12/2026
// (vedi docs/video-pannello-2026-12-28.md):
//   TempTest 1=110, 3=150, 5=210 °C  (2=150, 4=175 da manuale)
//   Air P1..P5 = 25 / 28 / 31 / 35 / 38 g/s
//   Pellet P3 = 44 %, P5 = 70 % (P1/P2/P4 interpolati)
//   Pascal P2 = 100, P5 = 160 Pa; AC min 230 / AC max 330 Pa
float tFumi = 24.0;      // °C
float tAcqua = 22.0;     // °C
float tSet = 65.0;       // °C
float pressione = 0.0;   // Pa
float giri = 0;          // portata aria, g/s
float coclea = 0;        // %
int   potenza = 3;       // 1..5
int   stato = 0;         // 0 OFF, 1 ACC, 2 RUN, 3 STOP
bool  richiestaOn = false;
uint32_t tState = 0;
uint32_t tLast = 0;

const float TARGET_FUMI[6] = {0, 110, 150, 150, 175, 210};
const float ARIA_P[6]      = {0, 25, 28, 31, 35, 38};
const float COCLEA_P[6]    = {0, 20, 30, 44, 57, 70};
const float PASCAL_P[6]    = {0, 80, 100, 120, 140, 160};

// ---------------------------------------------------------------------

float rnd(float amp) { return ((float)random(-1000, 1000) / 1000.0) * amp; }

void updateSim() {
  uint32_t now = millis();
  float dt = (now - tLast) / 1000.0;
  if (dt > 1.0) dt = 1.0;
  tLast = now;
  float simdt = dt * 10.0;   // tempo accelerato 10x

  switch (stato) {
    case 0:  // OFF
      tFumi += (24.0 - tFumi) * 0.05 * simdt;
      tAcqua += (22.0 - tAcqua) * 0.02 * simdt;
      giri = 0; coclea = 0; pressione = 0;
      if (richiestaOn) { stato = 1; tState = now; }
      break;

    case 1:  // ACCENSIONE
      tFumi += (135.0 - tFumi) * 0.06 * simdt;
      giri = 32 + rnd(2);                 // Air AR 32 g/s
      coclea = 20;                        // Pellet AC 20 %
      pressione = 280 + rnd(20);          // finestra AC 230..330 Pa
      if (tFumi > 120) { stato = 2; tState = now; }
      if (!richiestaOn) { stato = 3; tState = now; }
      break;

    case 2:  // LAVORO
      {
        float target = TARGET_FUMI[potenza] + rnd(4);
        tFumi += (target - tFumi) * 0.08 * simdt;
        giri = ARIA_P[potenza] + rnd(1.5);
        coclea = COCLEA_P[potenza] + rnd(1.5);
        pressione = PASCAL_P[potenza] + rnd(4);

        // acqua verso il set point, riscaldata dai fumi
        if (tFumi > 90) {
          float calore = (tFumi - 80) / 130.0;
          tAcqua += calore * 0.35 * simdt;
          if (tAcqua > tSet) tAcqua = tSet + rnd(0.3);
        } else {
          tAcqua -= 0.05 * simdt;
        }
        if (!richiestaOn) { stato = 3; tState = now; }
      }
      break;

    case 3:  // SPEGNIMENTO
      tFumi += (40.0 - tFumi) * 0.04 * simdt;
      giri = 20 + rnd(1);
      coclea = 0;
      pressione = 50 + rnd(5);
      tAcqua -= 0.04 * simdt;
      if (tFumi < 55) { stato = 0; }
      if (richiestaOn)  { stato = 1; tState = now; }
      break;
  }

  if (tAcqua < 18) tAcqua = 18;
  if (tFumi < 20) tFumi = 20;
  if (pressione < 0) pressione = 0;
}

const char* statoNome() {
  switch (stato) {
    case 1: return "ACCENSIONE";
    case 2: return "LAVORO";
    case 3: return "SPEGNIMENTO";
    default: return "SPENTA";
  }
}

// ---------------------------------------------------------------------
// API
// ---------------------------------------------------------------------

void handleLive() {
  String j = "{";
  j += "\"stato\":\"" + String(statoNome()) + "\",";
  j += "\"st\":" + String(stato) + ",";
  j += "\"tf\":" + String(tFumi, 1) + ",";
  j += "\"ta\":" + String(tAcqua, 1) + ",";
  j += "\"set\":" + String(tSet, 1) + ",";
  j += "\"pa\":" + String(pressione, 1) + ",";
  j += "\"aria\":" + String(giri, 1) + ",";
  j += "\"coclea\":" + String(coclea, 0) + ",";
  j += "\"pot\":" + String(potenza) + ",";
  j += "\"on\":" + String(richiestaOn ? 1 : 0);
  j += "}";
  server.send(200, "application/json", j);
}

void handleSet() {
  if (server.hasArg("on")) richiestaOn = server.arg("on").toInt() != 0;
  if (server.hasArg("p")) {
    int p = server.arg("p").toInt();
    if (p >= 1 && p <= 5) potenza = p;
  }
  if (server.hasArg("sp")) {
    float s = server.arg("sp").toFloat();
    if (s >= 40 && s <= 80) tSet = s;
  }
  server.send(200, "application/json", "{\"ok\":1}");
}

void handleStatus() {
  String j = "{";
  j += "\"ip\":\"" + (WiFi.status() == WL_CONNECTED ? WiFi.localIP().toString()
                                                    : WiFi.softAPIP().toString()) + "\",";
  j += "\"sta\":" + String(WiFi.status() == WL_CONNECTED ? 1 : 0) + ",";
  j += "\"ssid\":\"" + wifiSsid + "\",";
  j += "\"rssi\":" + String(WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0) + ",";
  j += "\"fw\":\"" + String(FW_VERSION) + "\"";
  j += "}";
  server.send(200, "application/json", j);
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
    ok ? "<meta charset=utf-8><body style='font-family:system-ui;background:#0f1216;color:#d7dee8'>"
         "<h3>Firmware aggiornato</h3><meta http-equiv=refresh content='10;url=/'>"
       : "<meta charset=utf-8><body style='font-family:system-ui;background:#0f1216;color:#d7dee8'>"
         "<h3>Errore aggiornamento</h3><a href='/'>indietro</a>");
  if (ok) { delay(700); ESP.restart(); }
}

// ---------------------------------------------------------------------
// Pagina
// ---------------------------------------------------------------------

const char PAGE[] PROGMEM = R"HTML(
<!doctype html><html lang=it><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Calgary</title>
<style>
:root{--bg:#0b0e12;--panel:#141a22;--line:#222c38;--txt:#dfe6ef;--dim:#7c8796;--acc:#4cc2ff;--ok:#5ce07a;--warn:#ffb454;--bad:#ff6b6b}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font:14px/1.45 system-ui,sans-serif}
header{display:flex;gap:14px;align-items:center;padding:12px 18px;background:var(--panel);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:5;flex-wrap:wrap}
h1{font-size:15px;margin:0;letter-spacing:.4px}
.pill{font:12px ui-monospace,monospace;padding:4px 10px;border-radius:999px;border:1px solid var(--line);color:var(--dim)}
.pill.on{color:var(--ok);border-color:var(--ok)}
.pill.acc{color:var(--warn);border-color:var(--warn)}
.pill.stop{color:var(--bad);border-color:var(--bad)}
main{padding:16px;display:grid;gap:14px;max-width:1150px;margin:0 auto}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.k{font-size:11px;color:var(--dim);text-transform:uppercase;letter-spacing:.6px}
.v{font:600 28px/1.1 ui-monospace,monospace;margin-top:6px}
.u{font-size:13px;color:var(--dim);font-weight:400}
.sub{font-size:11px;color:var(--dim);margin-top:4px}
canvas{width:100%;height:220px;display:block}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
button{background:#0e141b;color:var(--txt);border:1px solid var(--line);border-radius:9px;padding:9px 14px;font:13px ui-monospace,monospace;cursor:pointer}
button:hover{border-color:var(--acc)}
button.sel{background:var(--acc);color:#04121b;border-color:var(--acc);font-weight:700}
button.big{padding:12px 22px;font-size:15px}
button.on{background:var(--ok);color:#03120a;border-color:var(--ok);font-weight:700}
.legend{display:flex;gap:16px;font:12px ui-monospace,monospace;color:var(--dim);margin-bottom:8px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}
input{background:#0e141b;color:var(--txt);border:1px solid var(--line);border-radius:8px;padding:8px 10px;font:13px ui-monospace,monospace;width:100%}
.tag{font:11px ui-monospace,monospace;color:var(--dim)}
</style>
<header>
  <h1>Calgary</h1>
  <span class="pill" id="stato">...</span>
  <span class="tag" id="net">...</span>
</header>

<main>
<section class=card>
  <div class=grid>
    <div><div class=k>T. fumi</div><div class=v id=tf>--<span class=u> °C</span></div></div>
    <div><div class=k>T. acqua</div><div class=v id=ta>--<span class=u> °C</span></div><div class=sub id=delta>--</div></div>
    <div><div class=k>Set point</div><div class=v id=set>--<span class=u> °C</span></div></div>
    <div><div class=k>Tiraggio</div><div class=v id=pa>--<span class=u> Pa</span></div></div>
    <div><div class=k>Portata aria</div><div class=v id=rpm>--<span class=u> g/s</span></div></div>
    <div><div class=k>Coclea</div><div class=v id=coclea>--<span class=u> %</span></div></div>
  </div>
</section>

<section class=card>
  <div class=legend>
    <span><span class=dot style="background:#ffb454"></span>T. fumi</span>
    <span><span class=dot style="background:#4cc2ff"></span>T. acqua</span>
    <span><span class=dot style="background:#7c8796"></span>target fumi</span>
  </div>
  <canvas id=chart></canvas>
</section>

<section class=card>
  <div class=row>
    <button class="big" id=btnOn onclick=toggleOn()>Accendi</button>
    <span style="width:12px"></span>
    <button id=pb1 onclick="setPot(1)">P1</button>
    <button id=pb2 onclick="setPot(2)">P2</button>
    <button id=pb3 onclick="setPot(3)">P3</button>
    <button id=pb4 onclick="setPot(4)">P4</button>
    <button id=pb5 onclick="setPot(5)">P5</button>
    <span style="width:12px"></span>
    <button onclick="bumpSet(-1)">Set −</button>
    <span class=tag id=setLabel>65 °C</span>
    <button onclick="bumpSet(1)">Set +</button>
  </div>
</section>

<section class=card>
  <div class=k style="margin-bottom:8px">Rete WiFi</div>
  <div class=row>
    <input id=ssid placeholder="SSID (2.4 GHz)" style="flex:1;min-width:160px">
    <input id=wpass type=password placeholder="password" style="flex:1;min-width:160px">
    <button onclick=setWifi()>Connetti</button>
  </div>
  <div class=tag id=wifist style="margin-top:8px"></div>
</section>

<section class=card>
  <form method=POST action=/update enctype=multipart/form-data>
    <div class=k style="margin-bottom:8px">Aggiorna firmware</div>
    <div class=row>
      <input type=file name=firmware accept=".bin" style="flex:1">
      <button type=submit>Carica</button>
    </div>
  </form>
  <div class=tag id=fwinfo style="margin-top:8px"></div>
</section>
</main>

<script>
let on=false, pot=3, set=65, hist=[], MAX=120;

function fmt(n,d){ return (n==null?'--':Number(n).toFixed(d==null?0:d)); }

async function poll(){
  try{
    const r=await fetch('/api/live'); const j=await r.json();
    document.getElementById('tf').innerHTML = fmt(j.tf,1)+'<span class=u> °C</span>';
    document.getElementById('ta').innerHTML = fmt(j.ta,1)+'<span class=u> °C</span>';
    document.getElementById('set').innerHTML = fmt(j.set,1)+'<span class=u> °C</span>';
    document.getElementById('pa').innerHTML = fmt(j.pa,1)+'<span class=u> Pa</span>';
    document.getElementById('rpm').innerHTML = fmt(j.aria,1)+'<span class=u> g/s</span>';
    document.getElementById('coclea').innerHTML = fmt(j.coclea)+'<span class=u> %</span>';
    document.getElementById('delta').textContent = 'Δ ' + fmt(j.set - j.ta,1) + ' °C dal set';

    on = j.on==1; pot = j.pot; set = j.set;
    const b=document.getElementById('btnOn');
    b.textContent = on ? 'Spegni' : 'Accendi';
    b.className = on ? 'big on' : 'big';

    const p=document.getElementById('stato');
    p.textContent = j.stato;
    p.className = 'pill ' + (j.st==2?'on':(j.st==1?'acc':(j.st==3?'stop':'')));

    document.querySelectorAll('button').forEach(x=>x.classList.remove('sel'));
    const pb=document.getElementById('pb'+pot); if(pb) pb.classList.add('sel');
    document.getElementById('setLabel').textContent = fmt(set,0)+' °C';

    hist.push({tf:j.tf, ta:j.ta, tg: (j.st==2? [0,110,150,150,175,210][pot] : null)});
    if(hist.length>MAX) hist.shift();
    draw();
  }catch(e){}
}

function draw(){
  const c=document.getElementById('chart');
  const dpr=window.devicePixelRatio||1;
  const w=c.clientWidth, h=c.clientHeight;
  if(c.width!==w*dpr||c.height!==h*dpr){ c.width=w*dpr; c.height=h*dpr; }
  const g=c.getContext('2d'); g.setTransform(dpr,0,0,dpr,0,0); g.clearRect(0,0,w,h);

  const pad=10, minT=0, maxT=240;
  const y=v=>h-pad-((v-minT)/(maxT-minT))*(h-2*pad);

  g.strokeStyle='#222c38'; g.lineWidth=1;
  for(let v=0; v<=240; v+=60){ g.beginPath(); g.moveTo(pad,y(v)); g.lineTo(w-pad,y(v)); g.stroke(); }

  function line(key,color){
    g.strokeStyle=color; g.lineWidth=2; g.beginPath();
    let started=false;
    hist.forEach((s,i)=>{
      if(s[key]==null) return;
      const x=pad+(i/(MAX-1))*(w-2*pad);
      if(!started){ g.moveTo(x,y(s[key])); started=true; } else g.lineTo(x,y(s[key]));
    });
    g.stroke();
  }
  line('tg','#4a5566');
  line('ta','#4cc2ff');
  line('tf','#ffb454');
}

async function toggleOn(){ await fetch('/api/set?on='+(on?0:1)); poll(); }
async function setPot(p){ await fetch('/api/set?p='+p); poll(); }
async function bumpSet(d){
  let s=Math.min(80,Math.max(40,set+d));
  await fetch('/api/set?sp='+s); poll();
}
async function setWifi(){
  const s=encodeURIComponent(document.getElementById('ssid').value);
  const p=encodeURIComponent(document.getElementById('wpass').value);
  await fetch('/api/wifi?ssid='+s+'&pass='+p);
  setTimeout(netstatus,1500); setTimeout(netstatus,5000);
}
async function netstatus(){
  try{
    const r=await fetch('/api/status'); const j=await r.json();
    document.getElementById('net').textContent = j.rssi+' dBm · '+j.ip;
    document.getElementById('wifist').textContent = j.sta
      ? 'Connesso a '+j.ssid+' · '+j.ip+' · '+j.rssi+' dBm'
      : 'Non connesso' + (j.ssid ? ' a '+j.ssid : '') + ' — usa l AP Calgary-485 su 192.168.4.1';
    document.getElementById('fwinfo').textContent = 'Firmware '+j.fw+' · OTA hostname calgary / password calgary';
  }catch(e){}
}

setInterval(poll,1000);
setInterval(netstatus,4000);
poll(); netstatus();
window.addEventListener('resize',draw);
</script>
</html>
)HTML";

void handleRoot() { server.send_P(200, "text/html", PAGE); }

// ---------------------------------------------------------------------

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\nCalgary dashboard (simulatore)");

  randomSeed(esp_random());

  prefs.begin("calgary", true);
  wifiSsid = prefs.getString("ssid", "");
  wifiPass = prefs.getString("pass", "");
  prefs.end();

  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP(AP_SSID, AP_PASS);
  Serial.print("AP: "); Serial.println(WiFi.softAPIP());

  if (wifiSsid.length() > 0) {
    WiFi.begin(wifiSsid.c_str(), wifiPass.c_str());
    uint32_t t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) delay(400);
    if (WiFi.status() == WL_CONNECTED) {
      Serial.print("IP: "); Serial.println(WiFi.localIP());
    }
  }

  server.on("/", handleRoot);
  server.on("/api/live", handleLive);
  server.on("/api/set", handleSet);
  server.on("/api/status", handleStatus);
  server.on("/api/wifi", handleWifi);
  server.on("/update", HTTP_POST, handleUpdateDone, handleUpdateUpload);
  server.begin();

  ArduinoOTA.setHostname("calgary");
  ArduinoOTA.setPassword("calgary");
  ArduinoOTA.begin();

  tLast = millis();
}

void loop() {
  server.handleClient();
  ArduinoOTA.handle();
  updateSim();
  delay(20);
}
