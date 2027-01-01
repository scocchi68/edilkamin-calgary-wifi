# -*- coding: utf-8 -*-
"""Genera nas/site/index.html (dashboard spaccato caldaia) a partire dalla
tabella parametri in ha/www/caldaia-param-table.js (GROUPS/COLORS).

Uso:  python nas/build_dashboard.py
Env:  HA_DASHBOARD_URL  (link "Home Assistant" in alto, default: http://homeassistant.local:8123/caldaia-dashboard)
"""
import os, sys, random, math
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
card = open(os.path.join(HERE, '..', 'ha', 'www', 'caldaia-param-table.js'), encoding='utf-8').read()
i = card.find('const COLORS')
j = card.find('];', card.find('const GROUPS', i)) + 2
data_js = card[i:j]
assert 'const GROUPS' in data_js and 'const COLORS' in data_js
print('estratti', len(data_js), 'caratteri di COLORS+GROUPS')

# ---- pellet nel serbatoio (cerchi generati con riflesso, ritagliati dal clipPath) ----
random.seed(7)
cols = ['#d99a4e', '#c4843c', '#e8b062', '#b87a38']
pellet_circles = []
for py in range(136, 302, 10):
    for px in range(296, 440, 10):
        jx = px + random.uniform(-2.6, 2.6)
        jy = py + random.uniform(-2.6, 2.6)
        r = random.uniform(2.7, 3.5)
        c = random.choice(cols)
        pellet_circles.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (jx, jy, r, c))
        if random.random() < 0.45:
            pellet_circles.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#ffe6b0" opacity=".5"/>' % (jx - 0.9, jy - 1.0, r * 0.32))
PELLETS = '\n        '.join(pellet_circles)
print('pellet circles:', len(pellet_circles))

# ---- giri rotori con palette curve ----
def spokes(n, r1, r2, w=3.2, color='#58c7ff'):
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x1, y1 = r1 * math.cos(a), r1 * math.sin(a)
        x2, y2 = r2 * math.cos(a), r2 * math.sin(a)
        out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f" stroke-linecap="round"/>' % (x1, y1, x2, y2, color, w))
    return ''.join(out)

def curved(n, r1, r2, bend=0.55, w=3.2, color='#58c7ff'):
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        a2 = a + bend
        rm = (r1 + r2) / 2 * 1.08
        x1, y1 = r1 * math.cos(a), r1 * math.sin(a)
        x2, y2 = r2 * math.cos(a2), r2 * math.sin(a2)
        cx, cy = rm * math.cos(a + bend * 0.45), rm * math.sin(a + bend * 0.45)
        out.append('<path d="M%.1f %.1f Q%.1f %.1f %.1f %.1f" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round"/>' % (x1, y1, cx, cy, x2, y2, color, w))
    return ''.join(out)

FAN_AIR = curved(6, 4.5, 17, 0.75, 3.0, '#58c7ff') + '<circle cx="0" cy="0" r="4.5" fill="#58c7ff"/>'
FAN_FUMI = curved(8, 7, 33, 0.55, 3.8, '#9fb3c8') + '<circle cx="0" cy="0" r="6" fill="#9fb3c8"/>'
PUMP = curved(6, 4.5, 18, 0.8, 3.0, '#58c7ff') + '<circle cx="0" cy="0" r="4.5" fill="#58c7ff"/>'
AUGER = curved(5, 3.5, 10, 0.9, 2.3, '#e0a050') + '<circle cx="0" cy="0" r="3.2" fill="#e0a050"/>'

# ---- vite della coclea (filetti trasversali) ----
ax0, ay0, ax1, ay1 = 362.0, 300.0, 535.0, 488.0
_dx, _dy = ax1 - ax0, ay1 - ay0
_L = math.hypot(_dx, _dy)
ux, uy = _dx / _L, _dy / _L
px_, py_ = -uy, ux
_s = []
_k = -1
while _k * 18.0 < _L + 18.0:
    d = _k * 18.0
    xx, yy = ax0 + ux * d, ay0 + uy * d
    h = 6.3
    _s.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (xx - px_ * h, yy - py_ * h, xx + px_ * h, yy + py_ * h))
    _k += 1
SCREW = ''.join(_s)
print('screw ticks:', len(_s), 'pitch vettore: %.2f %.2f' % (ux * 18, uy * 18))

HTML = r'''<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#080c12">
<title>Caldaia — Calgary 24 kW</title>
<style>
:root{
  --bg:#080c12; --bg-2:#0c121b; --panel:#111a25; --panel-2:#0d141d;
  --line:#1f2c3b; --line-2:#2a3a4d; --txt:#e9f0f8; --dim:#93a3b6; --dim-2:#6f8094;
  --acc:#58c7ff; --acc-2:#2e9fe6; --ok:#5fe08a; --warn:#ffb85a; --off:#ff7a7a; --violet:#b592ff;
  --shadow:0 14px 34px rgba(0,0,0,.30);
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{
  margin:0; min-height:100vh; color:var(--txt);
  font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Ubuntu,sans-serif;
  background:
    radial-gradient(900px 480px at 88% -8%, rgba(255,150,60,.10), transparent 62%),
    radial-gradient(700px 440px at -6% 108%, rgba(88,199,255,.09), transparent 60%),
    linear-gradient(180deg, var(--bg-2), var(--bg) 42%);
  background-attachment:fixed;
}
.wrap{max-width:1180px;margin:0 auto;padding:20px 16px 44px}
header.top{display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between;margin-bottom:16px}
.brand{display:flex;align-items:center;gap:13px;min-width:0}
.mark{width:46px;height:46px;flex:none;border-radius:13px;display:grid;place-items:center;color:#1d0d02;
  background:linear-gradient(135deg,#ffcf7a,#ff8a3d);box-shadow:0 8px 26px rgba(255,138,61,.30)}
.mark svg{width:25px;height:25px}
h1{font-size:clamp(20px,2.6vw,27px);line-height:1.1;margin:0;letter-spacing:-.02em}
h1 span{font-size:.62em;color:var(--dim);font-weight:500;letter-spacing:0;margin-left:4px}
.sub{color:var(--dim);font-size:12.5px;margin-top:3px}
.hostbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.pill{display:inline-flex;align-items:center;gap:7px;font:12px ui-monospace,SFMono-Regular,Consolas,monospace;
  color:var(--dim);background:#0a1119;border:1px solid var(--line);border-radius:999px;padding:6px 11px;text-decoration:none}
.pill.link:hover{color:#fff;border-color:var(--line-2)}
.pill.state{font:600 12.5px system-ui,sans-serif;letter-spacing:.02em;padding:7px 13px}
.pill.state .dot{width:8px;height:8px;border-radius:50%;background:#6f8094}
.pill.state.on{color:#a8f0bf;border-color:rgba(95,224,138,.35);background:rgba(95,224,138,.08)}
.pill.state.on .dot{background:var(--ok);box-shadow:0 0 9px rgba(95,224,138,.8)}
.pill.state.off{color:#ffb4b4;border-color:rgba(255,122,122,.30);background:rgba(255,122,122,.06)}
.pill.state.off .dot{background:var(--off)}
.tabsrow{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:14px}
.tabs{display:inline-flex;align-items:center;gap:4px;background:#0b121b;border:1px solid var(--line);padding:4px;border-radius:999px}
.tab{appearance:none;border:0;background:transparent;color:var(--dim);font:600 13.5px system-ui,sans-serif;padding:8px 18px;border-radius:999px;cursor:pointer;transition:color .15s,background .15s}
.tab:hover{color:var(--txt)}
.tab.sel{background:linear-gradient(180deg,#70d0ff,#35a4ea);color:#03111c;box-shadow:0 4px 14px rgba(88,199,255,.22)}
.chipwarn{font:600 12px system-ui,sans-serif;color:#ffd08a;background:rgba(255,184,90,.10);border:1px solid rgba(255,184,90,.35);border-radius:999px;padding:6px 12px}
.demo{appearance:none;cursor:pointer;background:#0b121b;border:1px solid var(--line);border-radius:999px;color:var(--dim);font:600 12.5px system-ui,sans-serif;padding:8px 15px;transition:background .15s,border-color .15s,color .15s}
.demo:hover{color:var(--txt);border-color:var(--line-2)}
.demo.on{background:rgba(255,184,90,.14);border-color:rgba(255,184,90,.45);color:#ffd08a}
.chipdemo{font:600 12px system-ui,sans-serif;color:#ffd08a;background:rgba(255,184,90,.10);border:1px solid rgba(255,184,90,.35);border-radius:999px;padding:6px 12px}
.diagram-wrap{border-radius:20px;border:1px solid var(--line);background:linear-gradient(180deg,rgba(20,31,45,.92),rgba(11,18,27,.97));
  box-shadow:var(--shadow);padding:8px 10px 6px;overflow:hidden}
#boiler{display:block;width:100%;height:auto}
/* --- SVG boiler --- */
#boiler text{font-family:inherit}
#boiler .cbox{fill:rgba(17,26,37,.94);stroke:#243649;stroke-width:1.5}
#boiler #climaBox.heat{stroke:#ffb85a;fill:rgba(255,184,90,.08)}
#boiler .ct{font-size:11px;font-weight:700;letter-spacing:.1em;fill:#8fa1b5}
#boiler .cv{font-size:34px;font-weight:700;fill:#e9f0f8;letter-spacing:-.02em}
#boiler .cu{font-size:15px;font-weight:500;fill:#93a3b6}
#boiler .cs{font-size:12px;fill:#93a3b6}
#boiler .cs.cons{font-size:13.5px}
#boiler .cb{fill:#cfe0f0;font-weight:600}
#boiler .lbl{font-size:9.5px;font-weight:700;letter-spacing:.09em;fill:#6f8094}
#boiler .cv.st-on{fill:#8ef0ab}
#boiler .cv.st-off{fill:#ffb0a8}
#boiler .pipe-base{fill:none;stroke:#243649;stroke-width:20;stroke-linecap:round;stroke-linejoin:round}
#boiler .pipe-in{fill:none;stroke:#0b131c;stroke-width:13;stroke-linecap:round;stroke-linejoin:round}
#boiler .pipe-s-base{fill:none;stroke:#243649;stroke-width:15;stroke-linecap:round;stroke-linejoin:round}
#boiler .pipe-s-in{fill:none;stroke:#0b131c;stroke-width:9;stroke-linecap:round;stroke-linejoin:round}
#boiler .wflow{fill:none;stroke-width:5.5;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:6 16;animation:dashflow var(--d,3s) linear infinite}
#boiler .w-rit{stroke:var(--c-return,#3d8bff)}
#boiler .w-man{stroke:var(--c-flow,#58c7ff)}
#boiler .w-serp{stroke:url(#serpGrad)}
#boiler .auger-screw{animation:screwmove var(--d,1.2s) linear infinite}
#boiler .auger-screw line{stroke:#a8845a;stroke-width:3;stroke-linecap:round}
#boiler .pipe-hl{fill:none;stroke:#dbeaf7;stroke-width:3.5;stroke-linecap:round;stroke-linejoin:round;opacity:.12}
#boiler .pipe-s-hl{fill:none;stroke:#dbeaf7;stroke-width:2.5;stroke-linecap:round;stroke-linejoin:round;opacity:.12}
#boiler .dir-man{fill:var(--c-flow,#58c7ff);opacity:.92}
#boiler .dir-rit{fill:var(--c-return,#3d8bff);opacity:.92}
#boiler .radarrow{stroke:#0a1219;stroke-width:1}
#boiler .auger-dash{fill:none;stroke:#e0a050;stroke-width:5.5;stroke-linecap:round;stroke-dasharray:3 15;animation:dashauger var(--d,1.6s) linear infinite}
#boiler .air-dash{fill:none;stroke:#58c7ff;stroke-width:3.2;stroke-linecap:round;stroke-dasharray:4 12;animation:dashair var(--d,1s) linear infinite}
#boiler .smoke{fill:none;stroke:#8f9aa6;stroke-width:7;stroke-linecap:round;stroke-dasharray:10 22;animation:dashsmoke var(--d,1.8s) linear infinite}
#boiler .gasflow{fill:none;stroke:url(#gasGrad);stroke-width:4;stroke-linecap:round;stroke-dasharray:8 22;animation:dashgas var(--d,1.6s) linear infinite}
#boiler .pellet-drop circle{animation:pdrop 1.1s linear infinite}
#boiler .sparks circle{animation:spark 2.2s ease-out infinite;opacity:0}
#boiler.on #emberDots{animation:emberPulse 1.9s ease-in-out infinite}
.spin{animation:spin var(--d,2s) linear infinite;transform-box:fill-box;transform-origin:center}
.flame-anim{animation:flick .8s ease-in-out infinite;transform-box:fill-box;transform-origin:50% 100%}
.flame-anim.b{animation-delay:-.33s}
.puff{fill:#7c8794;opacity:0}
#boiler.on .puff{animation:puff 2.4s ease-out infinite}
#boiler.on .puff:nth-child(2){animation-delay:.8s}
#boiler.on .puff:nth-child(3){animation-delay:1.6s}
#boiler.off #fanAir,#boiler.off #fanFumi,#boiler.off #augerMotor,#boiler.off #pumpRotor,#boiler.off .wflow,#boiler.off .auger-screw,#boiler.off .auger-dash,#boiler.off .air-dash,#boiler.off .smoke,#boiler.off .gasflow,#boiler.off .pellet-drop circle,#boiler.off .flame-anim,#boiler.off .sparks circle{animation-play-state:paused}
#boiler.off .wflow{opacity:.7}
#boiler.off .smoke{opacity:.35}
#boiler.off .air-dash{opacity:.3}
#boiler.off .gasflow{opacity:.12}
#boiler.off .auger-screw{opacity:.4}
#boiler.off .sparks{opacity:0}
#boiler.off #emberDots{opacity:.35}
@keyframes dashflow{to{stroke-dashoffset:-440}}
@keyframes dashauger{to{stroke-dashoffset:-360}}
@keyframes dashair{to{stroke-dashoffset:-320}}
@keyframes dashsmoke{to{stroke-dashoffset:-640}}
@keyframes dashgas{to{stroke-dashoffset:-600}}
@keyframes screwmove{to{transform:translate(12.2px,13.25px)}}
@keyframes pdrop{0%{transform:translate(0,-12px);opacity:0}25%{opacity:1}100%{transform:translate(9px,12px);opacity:0}}
@keyframes spark{0%{transform:translate(0,0) scale(.6);opacity:0}15%{opacity:.95}100%{transform:translate(6px,-46px) scale(.3);opacity:0}}
@keyframes emberPulse{0%,100%{opacity:.8}50%{opacity:1}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes flick{0%,100%{transform:scaleY(1) skewX(0deg)}25%{transform:scaleY(1.05) skewX(1.4deg)}50%{transform:scaleY(.96) skewX(-1deg)}75%{transform:scaleY(1.04) skewX(.8deg)}}
@keyframes puff{0%{transform:translate(0,0) scale(.5);opacity:.55}100%{transform:translate(38px,-30px) scale(1.9);opacity:0}}
/* --- sezioni e tile --- */
h2.sec{display:flex;align-items:center;gap:10px;font-size:12px;letter-spacing:.12em;text-transform:uppercase;
  color:var(--dim);margin:22px 4px 10px;font-weight:700}
h2.sec::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,var(--line),transparent)}
h2.sec .hint{font:11px ui-monospace,monospace;color:var(--dim-2);letter-spacing:0;text-transform:none}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(165px,1fr));gap:10px}
.m{display:flex;align-items:center;gap:12px;padding:12px 14px;border-radius:16px;min-width:0;
  background:linear-gradient(180deg,rgba(22,33,47,.92),rgba(13,20,29,.96));border:1px solid var(--line);
  box-shadow:0 8px 22px rgba(0,0,0,.22);transition:border-color .15s,transform .15s}
.m:hover{border-color:var(--line-2);transform:translateY(-1px)}
.m.span2{grid-column:span 2}
@media(max-width:430px){.grid{grid-template-columns:repeat(2,1fr);gap:8px}.m{padding:10px 11px;gap:9px}.m.span2{grid-column:span 2}}
.mi{width:42px;height:42px;flex:none;border-radius:50%;display:grid;place-items:center;background:rgba(88,199,255,.12);color:var(--acc)}
.mi svg{width:21px;height:21px}
.mc{min-width:0;flex:1}
.mn{color:var(--dim);font-size:12.5px;line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mv{font-size:21px;font-weight:650;line-height:1.2;letter-spacing:-.01em;margin-top:2px;white-space:nowrap}
.mv small{font-size:12px;font-weight:500;color:var(--dim);margin-left:2px}
.mv.sm{font-size:16px}
.c-cyan{color:var(--acc);background:rgba(88,199,255,.12)}
.c-orange{color:var(--warn);background:rgba(255,184,90,.12)}
.c-red{color:var(--off);background:rgba(255,122,122,.12)}
.c-green{color:var(--ok);background:rgba(95,224,138,.11)}
.c-violet{color:var(--violet);background:rgba(181,146,255,.12)}
.c-blue{color:#7aa7ff;background:rgba(122,167,255,.12)}
.m.on{border-color:rgba(255,184,90,.42);background:linear-gradient(180deg,rgba(56,38,18,.72),rgba(16,21,29,.96))}
.m.on .mi{box-shadow:0 0 16px rgba(255,184,90,.28)}
.m.on .mv{color:#ffcf8a}
/* --- chart --- */
.chart{border-radius:18px;border:1px solid var(--line);background:linear-gradient(180deg,rgba(22,33,47,.90),rgba(13,20,29,.96));
  box-shadow:var(--shadow);padding:12px 14px 8px}
.chart svg{display:block;width:100%;height:auto}
.legend{display:flex;gap:16px;align-items:center;flex-wrap:wrap;font-size:12px;color:var(--dim);margin-bottom:4px}
.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;vertical-align:-1px}
.legend .dot-cyan{background:var(--acc)}
.legend .dot-orange{background:var(--warn)}
.chart-empty{color:var(--dim-2);font-size:13px;padding:26px 6px;text-align:center}
/* --- parametri --- */
.flagbar{display:flex;align-items:center;gap:12px;flex-wrap:wrap;justify-content:space-between;padding:12px 14px;margin:0 0 12px;border-radius:14px;border:1px solid var(--line);background:linear-gradient(180deg,rgba(22,33,47,.92),rgba(13,20,29,.96));box-shadow:0 8px 22px rgba(0,0,0,.22)}
.flagbar.on{border-color:rgba(255,184,90,.45);background:linear-gradient(180deg,rgba(56,38,18,.72),rgba(16,21,29,.96))}
.fl-txt{display:flex;flex-direction:column;gap:2px;min-width:0;flex:1}
.fl-txt b{font-size:14.5px}
.fl-txt small{color:var(--dim);font-size:12px}
.fl-state{font-size:12.5px;font-weight:600;color:var(--dim)}
.flagbar.on .fl-state{color:#ffd08a}
.flagbtn{appearance:none;cursor:pointer;border-radius:999px;padding:9px 16px;font:700 13px system-ui,sans-serif;border:1px solid rgba(255,184,90,.5);background:rgba(255,184,90,.14);color:#ffd08a;white-space:nowrap}
.flagbtn:hover{background:rgba(255,184,90,.22)}
.flagbar.on .flagbtn{border-color:rgba(255,122,122,.5);background:rgba(255,122,122,.12);color:#ffb4b4}
.flagbar.on .flagbtn:hover{background:rgba(255,122,122,.2)}
#editbar{position:sticky;top:8px;z-index:6;display:none;background:#1c1416;border:1px solid #e53935;border-radius:12px;padding:9px 12px;margin:0 0 10px;box-shadow:0 6px 20px rgba(0,0,0,.6);align-items:center;gap:9px;flex-wrap:wrap}
#editbar.on{display:flex}
#editbar input{width:115px;font-size:16px;padding:5px 7px;background:#0d0f12;color:#fff;border:1px solid #666;border-radius:7px}
#editbar button{cursor:pointer;border-radius:9px;padding:6px 13px;border:1px solid var(--line-2);background:#22303f;color:#fff;font-size:13px;font-weight:600}
#editbar button:hover{background:#2c3e52}
#editbar button.save{background:#2e7d32;border-color:#43a047}
.tblwrap{border-radius:16px;border:1px solid var(--line);background:linear-gradient(180deg,rgba(22,33,47,.92),rgba(13,20,29,.96));box-shadow:var(--shadow);overflow:auto}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{border-bottom:1px solid var(--line);padding:7px 9px;vertical-align:top;text-align:left}
th{background:#101924;color:var(--dim);font-size:11.5px;text-transform:uppercase;letter-spacing:.06em;position:sticky;top:0;z-index:1}
tr.grp td{font-weight:700;background:rgba(88,199,255,.07);color:#cfe6f8;font-size:12px;letter-spacing:.04em;text-transform:uppercase}
tbody tr:hover td{background:rgba(255,255,255,.025)}
th.k1{width:24%} th.k2{width:22%} th.k3{width:54%}
.num{cursor:pointer;padding:1px 4px;border-bottom:1px dotted #66788c;font-weight:650;border-radius:3px}
.num:hover{background:rgba(255,255,255,.10)}
.num.sel{background:#5b1a1a;border-bottom:2px solid #ff5252}
.dim{color:var(--dim)}
.note{color:var(--dim);font-size:12.5px;margin:10px 4px 0}
#msg{position:sticky;top:8px;z-index:8;display:none;margin:0 0 10px;padding:9px 13px;border-radius:11px;
  background:rgba(255,184,90,.12);border:1px solid rgba(255,184,90,.35);color:#ffe0b0;font-size:13px}
#msg.on{display:block}
#msg.err{background:rgba(255,122,122,.12);border-color:rgba(255,122,122,.4);color:#ffc4c0}
.hidden{display:none!important}
/* modalita' embed per tablet (?embed=1): solo spaccato + cronotermostati + storico */
html.embed .wrap{padding:6px 8px 10px;max-width:none}
html.embed header.top,html.embed .tabsrow,html.embed #par,html.embed #msg{display:none!important}
html.embed .diagram-wrap{border-radius:14px}
</style>
<script>if (new URLSearchParams(location.search).has('embed')) document.documentElement.classList.add('embed');</script>
</head>
<body>
<div class="wrap">
<header class="top">
  <div class="brand">
    <div class="mark" aria-hidden="true"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2.5c3.7 3.7 5.4 7.2 5.4 10.6a5.4 5.4 0 11-10.8 0c0-3.4 1.7-6.9 5.4-10.6zm0 14.6a3 3 0 003-3c0-1.5-.8-3-3-4.8-2.2 1.8-3 3.3-3 4.8a3 3 0 003 3z"/></svg></div>
    <div>
      <h1>Caldaia <span>Calgary 24 kW</span></h1>
      <div class="sub" id="agg">caricamento…</div>
    </div>
  </div>
  <div class="hostbar">
    <span id="pill" class="pill state"><span class="dot"></span><span id="pillTxt">…</span></span>
    <a class="pill link" href="/dashboard/">← Portale</a>
    <a class="pill link" href="__HA_DASH_URL__" target="_blank" rel="noopener">Home Assistant ↗</a>
  </div>
</header>

<div class="tabsrow">
  <div class="tabs">
    <button id="tabPan" class="tab sel" onclick="showTab('pan')">Spaccato caldaia</button>
    <button id="tabPar" class="tab" onclick="showTab('par')">Parametri</button>
  </div>
  <span id="modchip" class="chipwarn hidden">✏️ modifica parametri abilitata su HA</span>
  <button id="demoBtn" class="demo" type="button" onclick="toggleDemo()">▶ Anteprima</button>
  <span id="demoNote" class="chipdemo hidden">Anteprima: dati simulati · caldaia reale <span id="demoReal">SPENTA</span></span>
</div>

<div id="msg"></div>

<main id="pan">
  <div class="diagram-wrap">
<svg id="boiler" class="off" viewBox="0 0 1120 700" role="img" aria-label="Spaccato caldaia Calgary">
  <defs>
    <linearGradient id="caseGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#2b4058"/><stop offset=".12" stop-color="#1b2c3f"/>
      <stop offset=".55" stop-color="#132131"/><stop offset="1" stop-color="#0b131d"/>
    </linearGradient>
    <linearGradient id="intGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#0b121a"/><stop offset="1" stop-color="#05080c"/>
    </linearGradient>
    <linearGradient id="chamberGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#1c130d"/><stop offset="1" stop-color="#0c0806"/>
    </linearGradient>
    <radialGradient id="glowGrad" cx="50%" cy="55%" r="55%">
      <stop offset="0" stop-color="#ff9a4a" stop-opacity=".6"/>
      <stop offset=".5" stop-color="#ff6a1a" stop-opacity=".24"/>
      <stop offset="1" stop-color="#ff6a1a" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="emberGrad" cx="50%" cy="55%" r="55%">
      <stop offset="0" stop-color="#ffd35c" stop-opacity=".95"/>
      <stop offset=".45" stop-color="#ff7a1a" stop-opacity=".75"/>
      <stop offset="1" stop-color="#c2340a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="flameGrad" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0" stop-color="#ff5a12"/><stop offset=".45" stop-color="#ff8f1f"/><stop offset=".85" stop-color="#ffd35c"/><stop offset="1" stop-color="#fff0a8"/>
    </linearGradient>
    <linearGradient id="flameInner" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0" stop-color="#ffe07a"/><stop offset="1" stop-color="#fffbe0"/>
    </linearGradient>
    <linearGradient id="flameOuter" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0" stop-color="#e8380a"/><stop offset=".35" stop-color="#ff6a12"/><stop offset=".75" stop-color="#ff9a22"/><stop offset="1" stop-color="#ffc247"/>
    </linearGradient>
    <linearGradient id="flameMid" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0" stop-color="#ff9a1f"/><stop offset=".5" stop-color="#ffc94a"/><stop offset="1" stop-color="#ffe989"/>
    </linearGradient>
    <linearGradient id="flameCore" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0" stop-color="#ffe680"/><stop offset=".6" stop-color="#fff7c4"/><stop offset="1" stop-color="#ffffff"/>
    </linearGradient>
    <filter id="flameWarp" x="-50%" y="-50%" width="200%" height="200%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.014 0.028" numOctaves="2" seed="7" result="noise">
        <animate attributeName="baseFrequency" dur="2.6s" values="0.012 0.026;0.02 0.045;0.012 0.026" repeatCount="indefinite"/>
      </feTurbulence>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="15" xChannelSelector="R" yChannelSelector="G">
        <animate attributeName="scale" dur="1.9s" values="12;18;12" repeatCount="indefinite"/>
      </feDisplacementMap>
    </filter>
    <linearGradient id="serpGrad" gradientUnits="userSpaceOnUse" x1="560" y1="320" x2="560" y2="160">
      <stop id="serpCold" offset="0" stop-color="#3d8bff"/>
      <stop id="serpHot" offset="1" stop-color="#ff8a3d"/>
    </linearGradient>
    <linearGradient id="gasGrad" gradientUnits="userSpaceOnUse" x1="560" y1="480" x2="700" y2="180">
      <stop offset="0" stop-color="#ff8a3d"/><stop offset=".45" stop-color="#ffb85a"/>
      <stop offset=".75" stop-color="#b08a6a"/><stop offset="1" stop-color="#7f8ea0"/>
    </linearGradient>
    <linearGradient id="hopperGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#241a12"/><stop offset="1" stop-color="#120d08"/>
    </linearGradient>
    <radialGradient id="exchGlow" cx="50%" cy="80%" r="70%">
      <stop offset="0" stop-color="#ff8a3d" stop-opacity=".5"/>
      <stop offset="1" stop-color="#ff8a3d" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="radFin" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#16293b"/><stop offset=".5" stop-color="#2c4a66"/><stop offset="1" stop-color="#132232"/>
    </linearGradient>
    <pattern id="cutHatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="7" height="7" fill="#2c4258"/>
      <line x1="0" y1="0" x2="0" y2="7" stroke="#7d9cb8" stroke-width="2" opacity=".6"/>
    </pattern>
    <clipPath id="hopClip"><path d="M298 138 H436 V214 L386 298 H342 L298 214 Z"/></clipPath>
    <clipPath id="augerClip"><rect x="320.5" y="381" width="256" height="26" rx="13" transform="rotate(47.4 448.5 394)"/></clipPath>
  </defs>

  <!-- ======== IMPIANTO CASA (sinistra) ======== -->
  <g id="house">
    <rect x="62" y="200" width="172" height="280" rx="18" fill="#101a25" stroke="#2a3a4d" stroke-width="1.5"/>
    <text x="148" y="223" text-anchor="middle" class="ct" style="font-size:12px">CASA</text>
    <text x="148" y="239" text-anchor="middle" class="cs" style="font-size:11px">impianto di riscaldamento</text>
    <!-- cronotermostato / termostato ambiente -->
    <rect id="climaBox" x="76" y="250" width="144" height="90" rx="12" fill="rgba(8,12,18,.72)" stroke="#2a3a4d" stroke-width="1.5"/>
    <text x="148" y="269" text-anchor="middle" class="lbl">TERMOSTATO · NSPANEL</text>
    <text x="148" y="299" text-anchor="middle" style="font-size:26px;font-weight:700;fill:#e9f0f8"><tspan id="vClimaCur">--</tspan><tspan class="cu" dx="3" style="font-size:13px">°C</tspan></text>
    <text x="148" y="321" text-anchor="middle" class="cs" style="font-size:11.5px">Set <tspan class="cb" id="vClimaSet">--</tspan> °C · <tspan class="cb" id="vClimaSt">--</tspan></text>
    <g>
      <rect x="92" y="356" width="112" height="110" rx="10" fill="#0a131c" stroke="#2e4a63" stroke-width="2"/>
      <line x1="100" y1="363" x2="196" y2="363" stroke="#3c5c7a" stroke-width="3.5" stroke-linecap="round"/>
      <line x1="100" y1="459" x2="196" y2="459" stroke="#3c5c7a" stroke-width="3.5" stroke-linecap="round"/>
      <g fill="url(#radFin)" stroke="#3c5c7a" stroke-width="1">
        <rect x="104" y="368" width="10" height="86" rx="5"/>
        <rect x="122" y="368" width="10" height="86" rx="5"/>
        <rect x="140" y="368" width="10" height="86" rx="5"/>
        <rect x="158" y="368" width="10" height="86" rx="5"/>
        <rect x="176" y="368" width="10" height="86" rx="5"/>
      </g>
    </g>
    <line x1="62" y1="380" x2="92" y2="380" stroke="#243649" stroke-width="12" stroke-linecap="round"/>
    <line x1="62" y1="440" x2="92" y2="440" stroke="#243649" stroke-width="12" stroke-linecap="round"/>
    <circle cx="62" cy="380" r="7" fill="#0b131c" stroke="#243649" stroke-width="3"/>
    <circle cx="62" cy="440" r="7" fill="#0b131c" stroke="#243649" stroke-width="3"/>
    <!-- passaggio acqua nel radiatore (colore da caldo a freddo) -->
    <g id="radFlow">
      <path d="M62 380 H188 V400 H100 V420 H188 V440 H62" fill="none" stroke="#13202d" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
      <path class="wflow radflow" data-f="0.083" d="M62 380 H143"/>
      <path class="wflow radflow" data-f="0.249" d="M143 380 H188 V400 H172"/>
      <path class="wflow radflow" data-f="0.416" d="M172 400 H100 V410"/>
      <path class="wflow radflow" data-f="0.583" d="M100 410 V420 H171"/>
      <path class="wflow radflow" data-f="0.749" d="M171 420 H188 V440 H144"/>
      <path class="wflow radflow" data-f="0.916" d="M144 440 H62"/>
      <polygon class="radarrow" data-f="0.16" points="138,374 150,380 138,386"/>
      <polygon class="radarrow" data-f="0.40" points="150,394 138,400 150,406"/>
      <polygon class="radarrow" data-f="0.60" points="138,414 150,420 138,426"/>
      <polygon class="radarrow" data-f="0.84" points="150,434 138,440 150,446"/>
    </g>
  </g>

  <!-- ======== CALDAIA (involucro + sezione) ======== -->
  <g id="casing">
    <!-- staffa a muro -->
    <rect x="286" y="90" width="478" height="12" rx="5" fill="#0d1620" stroke="#243649" stroke-width="1.5"/>
    <rect x="250" y="100" width="550" height="560" rx="28" fill="url(#caseGrad)" stroke="#3a5672" stroke-width="2.5"/>
    <!-- bordo di taglio della sezione -->
    <rect x="272" y="122" width="506" height="516" rx="20" fill="none" stroke="url(#cutHatch)" stroke-width="6"/>
    <rect x="275" y="125" width="500" height="510" rx="18" fill="url(#intGrad)" stroke="#2a4057" stroke-width="1.8"/>
    <!-- viti involucro -->
    <g fill="#1c3247" stroke="#4c6c88" stroke-width="1.5">
      <circle cx="266" cy="116" r="4.5"/><circle cx="784" cy="116" r="4.5"/>
      <circle cx="266" cy="644" r="4.5"/><circle cx="784" cy="644" r="4.5"/>
    </g>
    <!-- targhetta -->
    <rect x="300" y="103" width="124" height="18" rx="4" fill="#0d1620" stroke="#2e4a63" stroke-width="1"/>
    <text x="362" y="116" text-anchor="middle" style="font-size:9px;font-weight:700;letter-spacing:.12em;fill:#9fb6cc">EDILKAMIN</text>
    <text x="275" y="86" class="ct" style="font-size:11px">CALGARY 24 kW · SEZIONE</text>
  </g>

  <!-- ======== TUBAZIONI ACQUA ======== -->
  <g id="pipes">
    <!-- mandata: scambiatore -> alto -> casa -->
    <path class="pipe-base" d="M545 160 V56 H40 V380 H62"/>
    <path class="pipe-in" d="M545 160 V56 H40 V380 H62"/>
    <path class="pipe-hl" d="M545 160 V56 H40 V380 H62" transform="translate(-3,-3)"/>
    <path id="flowMan" class="wflow w-man" d="M545 160 V56 H40 V380 H62"/>
    <!-- ritorno: casa -> pompa -> montante -> scambiatore -->
    <path class="pipe-base" d="M62 440 H40 V606 H705 V320 H650"/>
    <path class="pipe-in" d="M62 440 H40 V606 H705 V320 H650"/>
    <path class="pipe-hl" d="M62 440 H40 V606 H705 V320 H650" transform="translate(-3,-3)"/>
    <path id="flowRit" class="wflow w-rit" d="M62 440 H40 V606 H705 V320 H650"/>
    <!-- frecce direzione -->
    <polygon class="dir-man" points="346,48 330,56 346,64"/>
    <polygon class="dir-rit" points="470,598 486,606 470,614"/>
    <!-- raccordi a flangia e valvola -->
    <ellipse cx="545" cy="100" rx="16" ry="5.5" fill="#22364b" stroke="#5b7c98" stroke-width="1.5"/>
    <ellipse cx="250" cy="606" rx="5.5" ry="16" fill="#22364b" stroke="#5b7c98" stroke-width="1.5"/>
    <polygon points="290,597 290,615 302,606" fill="#5b7c98"/>
    <polygon points="314,597 314,615 302,606" fill="#5b7c98"/>
    <line x1="302" y1="606" x2="302" y2="589" stroke="#6f8fa8" stroke-width="2"/>
    <line x1="294" y1="589" x2="310" y2="589" stroke="#6f8fa8" stroke-width="3" stroke-linecap="round"/>
  </g>

  <!-- serbatoio pellet -->
  <g id="hopper">
    <rect x="292" y="130" width="150" height="9" rx="4" fill="#3a2c1d" stroke="#6b543a" stroke-width="1.5"/>
    <rect x="350" y="123" width="34" height="7" rx="3.5" fill="#2b2016" stroke="#6b543a" stroke-width="1.2"/>
    <circle cx="308" cy="132" r="2.5" fill="#2b2016" stroke="#6b543a" stroke-width="1"/>
    <circle cx="426" cy="132" r="2.5" fill="#2b2016" stroke="#6b543a" stroke-width="1"/>
    <path d="M298 138 H436 V214 L386 298 H342 L298 214 Z" fill="url(#hopperGrad)" stroke="#5a4632" stroke-width="2"/>
    <g clip-path="url(#hopClip)">
      <g id="pelletsG">
        __PELLETS__
      </g>
      <path d="M304 140 V212 L344 294" fill="none" stroke="#fff" stroke-opacity=".07" stroke-width="7" stroke-linecap="round"/>
      <path d="M430 140 V212 L384 294" fill="none" stroke="#000" stroke-opacity=".28" stroke-width="9" stroke-linecap="round"/>
    </g>
    <path d="M298 138 H436 V214 L386 298 H342 L298 214 Z" fill="none" stroke="#5b4632" stroke-width="2.2"/>
    <rect x="306" y="146" width="122" height="48" rx="8" fill="rgba(8,12,18,.78)"/>
    <text x="367" y="162" text-anchor="middle" class="lbl" style="fill:#c8b08a">RISERVA PELLET</text>
    <text x="367" y="186" text-anchor="middle" style="font-size:20px;font-weight:700;fill:#ffd08a"><tspan id="vKg">-- kg</tspan></text>
  </g>

  <!-- coclea -->
  <g id="auger">
    <line x1="362" y1="300" x2="535" y2="488" stroke="#1a2a3a" stroke-width="26" stroke-linecap="round"/>
    <line x1="362" y1="300" x2="535" y2="488" stroke="#39536b" stroke-width="20" stroke-linecap="round"/>
    <line x1="362" y1="300" x2="535" y2="488" stroke="#0f0b07" stroke-width="15" stroke-linecap="round"/>
    <line x1="358" y1="296" x2="531" y2="484" stroke="#dbeaf7" stroke-opacity=".10" stroke-width="3" stroke-linecap="round"/>
    <g clip-path="url(#augerClip)">
      <line x1="366" y1="304" x2="529" y2="481" stroke="#5c4a35" stroke-width="4"/>
      <g class="auger-screw">__SCREW__</g>
    </g>
    <line class="auger-dash" x1="362" y1="300" x2="535" y2="488"/>
    <g transform="translate(391,332)">
      <circle r="17" fill="#132233" stroke="#5b7c98" stroke-width="2.5"/>
      <circle r="12" fill="#0a1219" stroke="#2e4a63" stroke-width="1"/>
      <g id="augerMotor" class="spin" style="--d:1.6s">__AUGER__</g>
    </g>
  </g>

  <!-- scambiatore -->
  <g id="exchanger">
    <rect x="452" y="160" width="198" height="180" rx="14" fill="#0c1620" stroke="#2a3a4d" stroke-width="1.5"/>
    <g stroke="#16222e" stroke-width="2">
      <line x1="462" y1="170" x2="462" y2="330"/><line x1="474" y1="170" x2="474" y2="330"/>
      <line x1="486" y1="170" x2="486" y2="330"/><line x1="498" y1="170" x2="498" y2="330"/>
      <line x1="510" y1="170" x2="510" y2="330"/><line x1="522" y1="170" x2="522" y2="330"/>
      <line x1="534" y1="170" x2="534" y2="330"/><line x1="546" y1="170" x2="546" y2="330"/>
      <line x1="558" y1="170" x2="558" y2="330"/><line x1="570" y1="170" x2="570" y2="330"/>
      <line x1="582" y1="170" x2="582" y2="330"/><line x1="594" y1="170" x2="594" y2="330"/>
      <line x1="606" y1="170" x2="606" y2="330"/><line x1="618" y1="170" x2="618" y2="330"/>
      <line x1="630" y1="170" x2="630" y2="330"/><line x1="642" y1="170" x2="642" y2="330"/>
    </g>
    <!-- fumi caldi che attraversano lo scambiatore -->
    <path class="gasflow" d="M560 340 C 566 300 590 280 606 246 C 618 220 632 212 642 206"/>
    <path class="gasflow" d="M592 340 C 598 304 616 286 628 252 C 638 226 640 216 644 210"/>
    <rect id="exchHot" x="452" y="238" width="198" height="102" rx="14" fill="url(#exchGlow)" opacity="0"/>
    <path class="pipe-s-base" d="M650 320 H475 V275 H625 V230 H475 V185 H545 V160"/>
    <path class="pipe-s-in" d="M650 320 H475 V275 H625 V230 H475 V185 H545 V160"/>
    <path class="pipe-s-hl" d="M650 320 H475 V275 H625 V230 H475 V185 H545 V160" transform="translate(-2,-2)"/>
    <path id="flowSerp" class="wflow w-serp wflow-serp" d="M650 320 H475 V275 H625 V230 H475 V185 H545 V160"/>
    <g fill="#1c3247" stroke="#4c6c88" stroke-width="1">
      <circle cx="461" cy="169" r="2.6"/><circle cx="641" cy="169" r="2.6"/>
      <circle cx="461" cy="331" r="2.6"/><circle cx="641" cy="331" r="2.6"/>
    </g>
    <text x="550" y="210" text-anchor="middle" class="lbl">SCAMBIATORE</text>
    <!-- condotto verso aspiratore -->
    <rect x="644" y="186" width="22" height="38" fill="#1b2a3a" stroke="#2a3a4d" stroke-width="1.5"/>
  </g>

  <!-- camera di combustione -->
  <g id="chamber">
    <ellipse id="glow" cx="545" cy="468" rx="122" ry="140" fill="url(#glowGrad)" opacity="0"/>
    <rect x="452" y="350" width="198" height="225" rx="20" fill="url(#chamberGrad)" stroke="#4a3526" stroke-width="2"/>
    <rect x="458" y="356" width="186" height="213" rx="16" fill="none" stroke="#241a12" stroke-width="1.5" stroke-dasharray="2 6"/>
    <text x="545" y="369" text-anchor="middle" class="lbl" style="fill:#8a7563">CAMERA DI COMBUSTIONE</text>
    <!-- fumi caldi che salgono dalla fiamma -->
    <path class="gasflow" d="M497 448 C 492 425 493 405 500 384"/>
    <path class="gasflow" d="M593 448 C 598 425 597 405 590 384"/>
    <!-- braciere -->
    <path d="M503 490 H587 L577 534 H513 Z" fill="#2b2119" stroke="#6b543a" stroke-width="2"/>
    <ellipse cx="545" cy="490" rx="42" ry="8" fill="#3a2c1d" stroke="#7a6248" stroke-width="1.8"/>
    <path d="M508 500 H582" stroke="#0d0906" stroke-width="2" opacity=".7"/>
    <g stroke="#1a130d" stroke-width="2">
      <line x1="526" y1="496" x2="522" y2="530"/><line x1="540" y1="496" x2="538" y2="530"/>
      <line x1="554" y1="496" x2="556" y2="530"/><line x1="568" y1="496" x2="572" y2="530"/>
    </g>
    <ellipse id="emberBed" cx="545" cy="504" rx="36" ry="13" fill="url(#emberGrad)" opacity=".15"/>
    <g id="emberDots">
      <circle cx="522" cy="506" r="4" fill="#d99a4e"/><circle cx="536" cy="512" r="4.2" fill="#e8b062"/>
      <circle cx="553" cy="505" r="4" fill="#c4843c"/><circle cx="567" cy="511" r="4.2" fill="#d99a4e"/>
      <circle cx="545" cy="517" r="3.6" fill="#b87a38"/>
    </g>
    <!-- pellet che cadono dalla coclea -->
    <g class="pellet-drop">
      <circle cx="530" cy="484" r="2.6" fill="#e8b062" style="animation-delay:0s"/>
      <circle cx="538" cy="482" r="2.4" fill="#d99a4e" style="animation-delay:.35s"/>
      <circle cx="546" cy="485" r="2.6" fill="#f0c070" style="animation-delay:.7s"/>
    </g>
    <!-- fiamma realistica (filtro turbolenza + strati) -->
    <g id="flameG" transform="translate(545,492)" style="opacity:0">
      <g filter="url(#flameWarp)">
        <g class="flame-anim">
          <path d="M0 4 C -30 2 -40 -22 -33 -44 C -28 -60 -18 -62 -16 -78 C -13 -92 -5 -98 2 -110 C 6 -96 14 -88 21 -74 C 30 -56 39 -38 35 -20 C 32 -6 18 4 0 4 Z" fill="url(#flameOuter)"/>
          <path d="M0 2 C -22 0 -29 -18 -24 -34 C -20 -46 -12 -50 -10 -62 C -8 -72 -2 -78 3 -86 C 5 -76 11 -70 16 -58 C 23 -44 29 -30 26 -16 C 23 -4 14 2 0 2 Z" fill="url(#flameMid)" opacity=".94"/>
          <path d="M0 0 C -14 0 -19 -12 -15 -24 C -12 -33 -6 -36 -4 -46 C -2 -53 1 -58 3 -64 C 4 -55 9 -50 12 -42 C 16 -31 18 -21 15 -11 C 13 -3 8 0 0 0 Z" fill="url(#flameCore)" opacity=".96"/>
        </g>
        <g class="flame-anim b">
          <path d="M-24 -4 C -42 -10 -50 -30 -44 -50 C -40 -64 -31 -64 -27 -54 C -23 -42 -16 -28 -14 -14 C -12 -6 -18 -2 -24 -4 Z" fill="url(#flameOuter)" opacity=".9"/>
          <path d="M24 -6 C 42 -14 50 -34 44 -54 C 40 -66 31 -66 27 -56 C 22 -42 16 -30 12 -16 C 10 -8 18 -4 24 -6 Z" fill="url(#flameOuter)" opacity=".86"/>
          <path d="M-22 -6 C -36 -12 -42 -28 -37 -44 C -33 -52 -28 -50 -25 -42 C -21 -32 -16 -22 -14 -12 C -13 -8 -18 -5 -22 -6 Z" fill="url(#flameMid)" opacity=".82"/>
          <path d="M22 -8 C 35 -16 42 -32 37 -46 C 33 -54 28 -52 25 -44 C 20 -34 15 -24 12 -14 C 11 -10 18 -7 22 -8 Z" fill="url(#flameMid)" opacity=".78"/>
        </g>
      </g>
    </g>
    <!-- scintille -->
    <g class="sparks">
      <circle cx="520" cy="452" r="1.8" fill="#ffd35c" style="animation-delay:0s"/>
      <circle cx="562" cy="440" r="1.5" fill="#ffb347" style="animation-delay:.6s"/>
      <circle cx="540" cy="428" r="1.6" fill="#ffe08a" style="animation-delay:1.1s"/>
      <circle cx="575" cy="458" r="1.3" fill="#ff9a3d" style="animation-delay:1.5s"/>
    </g>
    <!-- badge potenza -->
    <rect x="482" y="538" width="126" height="32" rx="9" fill="rgba(8,12,18,.82)" stroke="#3a2a20" stroke-width="1.2"/>
    <text x="494" y="559" class="lbl" style="fill:#ffb85a">POTENZA</text>
    <text x="598" y="561" text-anchor="end" style="font-size:19px;font-weight:700;fill:#ffd08a"><tspan id="vPot">--</tspan></text>
  </g>

  <!-- ventola aria -->
  <g id="airfan">
    <circle cx="425" cy="505" r="23" fill="#101a24" stroke="#2e4a63" stroke-width="2.5"/>
    <circle cx="425" cy="505" r="18" fill="#0a1219"/>
    <g transform="translate(425,505)"><g id="fanAir" class="spin" style="--d:1s">__FAN_AIR__</g></g>
    <path class="pipe-s-base" d="M448 505 H505 V500"/>
    <path class="pipe-s-in" d="M448 505 H505 V500"/>
    <path class="air-dash" d="M448 505 H505 V500"/>
    <polygon points="505,492 519,500 505,508" fill="#58c7ff"/>
    <rect x="290" y="420" width="110" height="62" rx="10" fill="rgba(17,26,37,.92)" stroke="#243649" stroke-width="1.2"/>
    <text x="302" y="439" class="lbl">ARIA COMBURENTE</text>
    <text x="302" y="470" style="font-size:23px;font-weight:700;fill:#e9f0f8"><tspan id="vAria">--</tspan><tspan class="cu" dx="3" style="font-size:12px">g/s</tspan></text>
  </g>

  <!-- pompa circolatore -->
  <g id="pump">
    <path d="M350 548 C 350 536 336 530 320 526" fill="none" stroke="#22364b" stroke-width="2.5" stroke-linecap="round"/>
    <rect x="342" y="547" width="16" height="11" rx="3" fill="#1c3247" stroke="#4c6c88" stroke-width="1.2"/>
    <rect x="331" y="556" width="38" height="30" rx="6" fill="#142434" stroke="#3a5670" stroke-width="2"/>
    <g stroke="#2a4057" stroke-width="1.5">
      <line x1="336" y1="563" x2="364" y2="563"/><line x1="336" y1="569" x2="364" y2="569"/><line x1="336" y1="575" x2="364" y2="575"/>
    </g>
    <circle cx="350" cy="606" r="27" fill="#101a24" stroke="#3a5670" stroke-width="3"/>
    <circle cx="350" cy="606" r="20" fill="#0a1219"/>
    <g transform="translate(350,606)"><g id="pumpRotor" class="spin" style="--d:0.85s">__PUMP__</g></g>
  </g>

  <!-- aspiratore fumi + canna fumaria -->
  <g id="flue">
    <path d="M700 158 V44 H812" class="pipe-base" style="stroke-width:22"/>
    <path d="M700 158 V44 H812" class="pipe-in" style="stroke-width:14"/>
    <path class="pipe-hl" d="M700 158 V44 H812" transform="translate(-3,-3)" style="opacity:.10"/>
    <path class="smoke" d="M700 158 V44 H812"/>
    <rect x="680" y="100" width="40" height="9" rx="3" fill="#2b4157" stroke="#5b7c98" stroke-width="1.2"/>
    <rect x="678" y="156" width="44" height="16" rx="4" fill="#22364b" stroke="#5b7c98" stroke-width="1.5"/>
    <circle cx="700" cy="205" r="42" fill="#0e1822" stroke="#3a5670" stroke-width="3"/>
    <circle cx="700" cy="205" r="34" fill="#0a1219"/>
    <g fill="#1c3247" stroke="#4c6c88" stroke-width="1">
      <circle cx="735" cy="190" r="3"/><circle cx="727" cy="232" r="3"/>
      <circle cx="673" cy="232" r="3"/><circle cx="665" cy="190" r="3"/>
    </g>
    <g transform="translate(700,205)"><g id="fanFumi" class="spin" style="--d:1.6s">__FAN_FUMI__</g></g>
    <g transform="translate(812,38)">
      <circle class="puff" r="7"/>
      <circle class="puff" r="9" cx="-4" cy="-6"/>
      <circle class="puff" r="6" cx="2" cy="6"/>
      <circle class="puff" r="8" cx="-8" cy="4" style="animation-delay:2s"/>
    </g>
    <text x="790" y="70" text-anchor="end" class="lbl" style="fill:#7f8ea0">FUMI</text>
  </g>

  <!-- ======== CALLOUT SINISTRA ======== -->
  <g>
    <rect class="cbox" x="60" y="96" width="176" height="92" rx="16"/>
    <text x="78" y="120" class="ct">MANDATA · Tm</text>
    <text x="78" y="158" class="cv"><tspan id="vMandata">--</tspan><tspan class="cu" dx="4">°C</tspan></text>
    <text x="78" y="178" class="cs">Set: <tspan class="cb" id="vSet">--</tspan> °C</text>
    <rect class="cbox" x="60" y="492" width="176" height="86" rx="16"/>
    <text x="78" y="516" class="ct">RITORNO</text>
    <text x="78" y="556" class="cv"><tspan id="vRitorno">--</tspan><tspan class="cu" dx="4">°C</tspan></text>
  </g>

  <!-- ======== CALLOUT DESTRA ======== -->
  <g>
    <rect class="cbox" x="832" y="14" width="272" height="98" rx="16"/>
    <text x="850" y="38" class="ct">FUMI · TERMOCOPPIA</text>
    <text x="850" y="78" class="cv"><tspan id="vFumi">--</tspan><tspan class="cu" dx="4">°C</tspan></text>
    <text x="850" y="99" class="cs">Fumi 0x1BD: <tspan class="cb" id="vFumi2">--</tspan> °C</text>

    <rect class="cbox" x="832" y="126" width="272" height="86" rx="16"/>
    <text x="850" y="150" class="ct">TIRAGGIO · PASCAL</text>
    <text x="850" y="190" class="cv"><tspan id="vPascal">--</tspan><tspan class="cu" dx="4">Pa</tspan></text>

    <rect class="cbox" x="832" y="226" width="272" height="86" rx="16"/>
    <text x="850" y="250" class="ct">T BOILER (Tb)</text>
    <text x="850" y="290" class="cv"><tspan id="vTb">--</tspan><tspan class="cu" dx="4">°C</tspan></text>

    <rect class="cbox" x="832" y="326" width="272" height="118" rx="16"/>
    <text x="850" y="350" class="ct">CENTRALINA · STATO</text>
    <text x="850" y="390" class="cv st-off" id="vStato">…</text>
    <text x="850" y="414" class="cs">Programma: <tspan class="cb" id="vProg">--</tspan></text>
    <text x="850" y="432" class="cs">Richiesta crono: <tspan class="cb" id="vRich">--</tspan></text>

    <rect class="cbox" x="832" y="458" width="272" height="144" rx="16"/>
    <text x="850" y="482" class="ct">CONSUMO PELLET</text>
    <text x="850" y="526" class="cv" style="font-size:40px"><tspan id="vCons">--</tspan><tspan class="cu" dx="4" style="font-size:17px">kg/h</tspan></text>
    <text x="850" y="554" class="cs cons">Stimato <tspan class="cb" id="vConsSt">--</tspan> kg/h</text>
    <text x="850" y="572" class="cs cons">Autonomia <tspan class="cb" id="vAuto">--</tspan> h</text>
    <text x="850" y="590" class="cs cons">Riserva pellet <tspan class="cb" id="vRis">--</tspan> kg</text>
  </g>
</svg>
  </div>

  <div id="sections"></div>

  <h2 class="sec"><span>Storico mandata</span><span class="hint" id="chartInfo"></span></h2>
  <div class="chart">
    <div class="legend"><span><i class="dot-cyan"></i>Mandata Tm</span><span><i class="dot-orange"></i>Set</span></div>
    <div id="chartBox"><div class="chart-empty">Raccolta dati in corso…</div></div>
  </div>
</main>

<main id="par" class="hidden">
  <div class="flagbar" id="flagbar">
    <div class="fl-txt">
      <b>✏️ Scrittura parametri EEPROM</b>
      <span id="flagState" class="fl-state">…</span>
      <small>Per modificare un valore serve il flag attivo. Ogni scrittura fa backup, log e verifica di rilettura; il flag resta attivo finché non lo disattivi.</small>
    </div>
    <button id="flagBtn" class="flagbtn" type="button" onclick="toggleFlag()">✏️ Abilita scrittura</button>
  </div>
  <div id="editbar">
    <span id="edlab"></span>
    <input id="edinp" type="number" inputmode="numeric">
    <button class="save" onclick="saveEdit()">💾 Salva</button>
    <button onclick="closeEdit()">✕</button>
  </div>
  <div class="tblwrap">
    <table>
      <thead><tr><th class="k1">Parametro</th><th class="k2">Valore</th><th class="k3">A cosa serve</th></tr></thead>
      <tbody id="ptbody"></tbody>
    </table>
  </div>
  <p class="note">Valori come memorizzati in scheda (×10 = %, s = secondi, °C×10 dove indicato). Clic su un numero per modificarlo: serve il flag <b>“Abilita modifica”</b> attivo su Home Assistant (backup, log e verifica automatici).</p>
</main>
</div>

<script>
/*__DATA__*/

const ICONS = {
  flameAlert: '<path d="M12 3c3.5 3.5 5 6.8 5 10a5 5 0 01-10 0c0-3.2 1.5-6.5 5-10z"/><path d="M12 10v4M12 16.5v.2"/>',
  radiator: '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 8v8M12 8v8M16 8v8"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
  power: '<path d="M12 3v9"/><path d="M6.3 6.3a8 8 0 1011.4 0"/>',
  bag: '<path d="M6 8h12l1 12H5L6 8z"/><path d="M9 8V6a3 3 0 016 0v2"/>',
  flag: '<path d="M5 21V4"/><path d="M5 5h12l-2.5 3.5L17 12H5"/>'
};
const svg = (n) => '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + (ICONS[n] || '') + '</svg>';

const TILES = [
  { t: 'Cronotermostati ECHO BUS', items: [
    { k: 'richiesta', n: 'Richiesta caldaia', i: 'flameAlert', c: 'orange', span: 2, b: 1 },
    { k: 'cgiorno', n: 'Giorno', i: 'radiator', c: 'orange', b: 1 },
    { k: 'cnotte', n: 'Notte', i: 'radiator', c: 'orange', b: 1 },
    { k: 'ctaverna', n: 'Taverna', i: 'radiator', c: 'orange', b: 1 },
  ]},
  { t: 'Dati dalla scheda', items: [
    { k: 'ora', n: 'Orologio scheda', i: 'clock', c: 'cyan', span: 2, sm: 1 },
    { k: 'start_ac', n: 'Start AC n.', i: 'power', c: 'violet' },
    { k: 'pell_kg', n: 'Pellet kg CAT', i: 'bag', c: 'amber', u: 'kg' },
    { k: 'time_go_p1', n: 'Time Go P1', i: 'clock', c: 'blue' },
    { k: 'time_go_p2', n: 'Time Go P2', i: 'clock', c: 'blue' },
    { k: 'time_go_p3', n: 'Time Go P3', i: 'clock', c: 'blue' },
    { k: 'time_go_p4', n: 'Time Go P4', i: 'clock', c: 'blue' },
    { k: 'time_go_p5', n: 'Time Go P5', i: 'clock', c: 'blue' },
    { k: 'flag_on', n: 'Flag ON', i: 'flag', c: 'green' },
    { k: 'flag_16', n: 'Flag 0x16', i: 'flag', c: 'red' },
  ]},
];

const esc = (v) => String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const hx = (n, w) => n.toString(16).toUpperCase().padStart(w, '0');
const $ = (id) => document.getElementById(id);
const clamp = (a, b, x) => Math.max(a, Math.min(b, x));
const EMBED = document.documentElement.classList.contains('embed');
// durate animazioni per potenza P1..P5 (secondi, piu' alto = piu' lento)
const PW = {
  flow:    [2.8, 2.0, 1.35, 0.85, 0.5],
  serp:    [3.2, 2.3, 1.55, 0.98, 0.58],
  pump:    [1.7, 1.35, 1.0, 0.7, 0.45],
  fanAir:  [1.05, 0.85, 0.66, 0.5, 0.36],
  fanFumi: [1.35, 1.08, 0.82, 0.6, 0.42],
  smoke:   [2.2, 1.75, 1.3, 0.95, 0.65],
  gas:     [2.5, 1.95, 1.45, 1.02, 0.7],
  screw:   [1.2, 0.95, 0.72, 0.52, 0.36],
  auger:   [3.3, 2.65, 2.0, 1.45, 1.0],
  air:     [1.7, 1.35, 1.0, 0.75, 0.55]
};
const pv = (arr, p) => arr[Math.max(0, Math.min(4, (parseInt(p, 10) || 1) - 1))];
let DATA = null, editing = null;

function setT(id, v) {
  const e = $(id);
  if (!e) return;
  e.textContent = (v === undefined || v === null || v === '' || v === 'unknown' || v === 'unavailable') ? '--' : String(v);
}

function tempRGB(t) {
  const stops = [[10, 61, 139, 255], [30, 69, 182, 255], [45, 255, 192, 77], [60, 255, 138, 61], [75, 255, 77, 61]];
  if (t === undefined || t === null || t === '' || isNaN(parseFloat(t))) return [88, 199, 255];
  const v = parseFloat(t);
  if (v <= stops[0][0]) return stops[0].slice(1);
  if (v >= stops[stops.length - 1][0]) return stops[stops.length - 1].slice(1);
  for (let i = 0; i < stops.length - 1; i++) {
    const a = stops[i], b = stops[i + 1];
    if (v >= a[0] && v <= b[0]) {
      const k = (v - a[0]) / (b[0] - a[0]);
      return [1, 2, 3].map(j => Math.round(a[j] + (b[j] - a[j]) * k));
    }
  }
  return [88, 199, 255];
}
function tempColor(t) {
  return 'rgb(' + tempRGB(t).join(',') + ')';
}
// colore acqua: temperatura + energia in base alla potenza (P1 tenue -> P5 caldo brillante)
function powerColor(rgb, p) {
  const pi = parseInt(p, 10) || 0;
  if (pi <= 0) return rgb;
  const k = clamp(0, 1, (pi - 1) / 4);
  const hot = [255, 72, 36];
  const mix = 0.35 * k;
  const c = rgb.map((v, i) => Math.round(v + (hot[i] - v) * mix));
  const br = 0.86 + k * 0.22;
  return c.map(v => Math.max(0, Math.min(255, Math.round(v * br))));
}

function setDur(sel, sec) {
  document.querySelectorAll(sel).forEach(el => { el.style.animationDuration = sec.toFixed(2) + 's'; });
}

function buildSections() {
  const host = $('sections');
  let html = '';
  for (const sec of TILES) {
    if (EMBED && sec.t === 'Dati dalla scheda') continue;
    html += '<h2 class="sec"><span>' + esc(sec.t) + '</span></h2><div class="grid">';
    for (const it of sec.items) {
      const cls = 'm' + (it.span === 2 ? ' span2' : '');
      html += '<div class="' + cls + '" data-k="' + it.k + '"><div class="mi c-' + it.c + '">' + svg(it.i) + '</div>' +
        '<div class="mc"><div class="mn">' + esc(it.n) + '</div><div class="mv' + (it.sm ? ' sm' : '') + '" data-v>--</div></div></div>';
    }
    html += '</div>';
  }
  host.innerHTML = html;
}

function syncSMIL() {
  const svgEl = $('boiler');
  if (!svgEl || !svgEl.pauseAnimations) return;
  if (svgEl.classList.contains('on')) svgEl.unpauseAnimations(); else svgEl.pauseAnimations();
}

let DEMO = false;
function demoData() {
  const d = JSON.parse(JSON.stringify(DATA));
  d.state = 'ON'; d.richiesta = 'on'; d.programma = 'Simulazione';
  d.crono = { giorno: 'on', notte: 'off', taverna: 'off' };
  d.clima = { state: 'heat', action: 'heating', set: (DATA.clima && DATA.clima.set) || '20', cur: (DATA.clima && DATA.clima.cur) || '19.6' };
  Object.assign(d.s, { potenza: '1', aria: '11.5', pascal: '9', tfumi: '118', cand_1bd: '38', tm_num: '54.8', cand_16e: '40.5', consumo_reale: '0.85', consumo: '0.95', autonomia: '46', tb: '38.5', flag_on: '1' });
  return d;
}

function toggleDemo() {
  DEMO = !DEMO;
  const b = $('demoBtn');
  if (b) { b.classList.toggle('on', DEMO); b.textContent = DEMO ? '■ Esci anteprima' : '▶ Anteprima'; }
  const n = $('demoNote');
  if (n) n.classList.toggle('hidden', !DEMO);
  if (DATA) render();
}

function getVal(k, D) {
  const d = D || DATA;
  const s = d.s || {}, c = d.crono || {};
  switch (k) {
    case 'richiesta': return d.richiesta;
    case 'cgiorno': return c.giorno; case 'cnotte': return c.notte; case 'ctaverna': return c.taverna;
    case 'ora': return s.ora; case 'start_ac': return s.start_ac; case 'pell_kg': return s.pell_kg;
    case 'time_go_p1': return s.time_go_p1; case 'time_go_p2': return s.time_go_p2; case 'time_go_p3': return s.time_go_p3;
    case 'time_go_p4': return s.time_go_p4; case 'time_go_p5': return s.time_go_p5;
    case 'flag_on': return s.flag_on; case 'flag_16': return s.flag_16;
  }
  return undefined;
}

function renderTiles(D) {
  for (const sec of TILES) for (const it of sec.items) {
    const el = document.querySelector('.m[data-k="' + it.k + '"]');
    if (!el) continue;
    const vEl = el.querySelector('[data-v]');
    const v = getVal(it.k, D);
    if (it.b) {
      const on = v === 'on' || v === 'ON' || v === 'heat' || v === true;
      vEl.textContent = on ? 'ON' : 'OFF';
      el.classList.toggle('on', on);
    } else {
      const txt = (v === undefined || v === null || v === '' || v === 'unknown' || v === 'unavailable') ? '--' : v;
      vEl.innerHTML = esc(txt) + (it.u ? ' <small>' + esc(it.u) + '</small>' : '');
    }
  }
}

function render() {
  if (!DATA) return;
  const src = DEMO ? demoData() : DATA;
  const s = src.s || {};
  const on = src.state === 'ON';
  const realOn = DATA.state === 'ON';
  const pill = $('pill');
  pill.className = 'pill state ' + (on ? 'on' : 'off');
  $('pillTxt').textContent = on ? 'ACCESA' : 'SPENTA';
  $('agg').textContent = 'aggiornato ' + (src.ts || '--') + ' · parametri ' + (src.params_ts || '--');
  $('modchip').classList.toggle('hidden', DATA.modifica !== 'on');
  const dr = $('demoReal'); if (dr) dr.textContent = realOn ? 'ACCESA' : 'SPENTA';

  // flag scrittura nella scheda Parametri
  const fb = $('flagbar');
  if (fb) {
    const fm = DATA.modifica === 'on';
    fb.classList.toggle('on', fm);
    $('flagState').textContent = fm ? 'Flag ATTIVO: puoi modificare i parametri' : 'Flag OFF: modifica bloccata';
    $('flagBtn').textContent = fm ? '🔒 Disabilita scrittura' : '✏️ Abilita scrittura';
  }

  // cronotermostato / termostato ambiente
  const cl = src.clima || {};
  setT('vClimaCur', cl.cur);
  setT('vClimaSet', cl.set);
  const cst = (cl.action === 'heating' || cl.state === 'heat') ? 'ON' : (cl.action === 'idle' ? 'attesa' : (cl.state === 'off' ? 'OFF' : (cl.state || '--')));
  setT('vClimaSt', cst);
  const clBox = $('climaBox');
  if (clBox) clBox.classList.toggle('heat', cl.action === 'heating' || cl.state === 'heat' || src.richiesta === 'on');

  setT('vMandata', s.tm_num); setT('vSet', s.set);
  setT('vRitorno', s.cand_16e);
  setT('vFumi', s.tfumi); setT('vFumi2', s.cand_1bd);
  setT('vPascal', s.pascal); setT('vTb', (s.tb === '--.' ? '--' : s.tb));
  setT('vProg', src.programma); setT('vRich', src.richiesta === 'on' ? 'ON' : 'OFF');
  setT('vAria', s.aria);
  setT('vCons', s.consumo_reale); setT('vConsSt', s.consumo); setT('vAuto', s.autonomia);
  const kg = parseFloat(s.kg);
  setT('vKg', (isNaN(kg) ? '--' : kg) + ' kg');
  setT('vRis', isNaN(kg) ? '--' : kg);

  const svgEl = $('boiler');
  const pot = parseInt(s.potenza, 10) || 0;
  const vStato = $('vStato');
  vStato.textContent = on ? 'ACCESA' : 'SPENTA';
  vStato.className.baseVal = 'cv ' + (on ? 'st-on' : 'st-off');
  setT('vPot', on ? String(pot) : 'OFF');

  // colori acqua: temperatura + energia in base alla potenza (P1..P5)
  const tmN = parseFloat(s.tm_num), ritN = parseFloat(s.cand_16e);
  const lp0 = (on && pot > 0) ? pot : 0;
  const cFArr = powerColor(tempRGB(tmN), lp0);
  const cRArr = powerColor(tempRGB(isNaN(ritN) ? tmN : ritN), lp0);
  const cFlow = 'rgb(' + cFArr.join(',') + ')', cRet = 'rgb(' + cRArr.join(',') + ')';
  svgEl.style.setProperty('--c-flow', cFlow);
  svgEl.style.setProperty('--c-return', cRet);
  $('serpCold').setAttribute('stop-color', cRet);
  $('serpHot').setAttribute('stop-color', cFlow);
  // gradiente di colore lungo il passaggio nel radiatore
  const rF = cFArr, rR = cRArr;
  document.querySelectorAll('.radflow').forEach(el => {
    const f = parseFloat(el.dataset.f) || 0;
    const c = rF.map((v, k) => Math.round(v + (rR[k] - v) * f));
    el.style.stroke = 'rgb(' + c.join(',') + ')';
  });
  document.querySelectorAll('.radarrow').forEach(el => {
    const f = parseFloat(el.dataset.f) || 0;
    const c = rF.map((v, k) => Math.round(v + (rR[k] - v) * f));
    el.style.fill = 'rgb(' + c.join(',') + ')';
  });
  svgEl.classList.toggle('off', !on);
  svgEl.classList.toggle('on', on);
  syncSMIL();

  // fiamma
  const fl = $('flameG');
  if (on && pot > 0) {
    fl.setAttribute('transform', 'translate(545,492) scale(' + (0.92 + pot * 0.055).toFixed(2) + ',' + (0.6 + pot * 0.1).toFixed(2) + ')');
    fl.style.opacity = 1;
    $('glow').style.opacity = (0.28 + pot * 0.1).toFixed(2);
  } else {
    fl.style.opacity = 0;
    $('glow').style.opacity = 0;
  }

  // livello pellet nel serbatoio
  const f = isNaN(kg) ? 0.6 : clamp(0.08, 1, kg / 150);
  $('pelletsG').setAttribute('transform', 'translate(0 ' + ((1 - f) * 165).toFixed(1) + ')');

  // bagliore braci e scambiatore
  const ember = $('emberBed');
  if (ember) ember.style.opacity = (on && pot > 0) ? (0.45 + pot * 0.1).toFixed(2) : 0.15;
  const eh = $('exchHot');
  if (eh) eh.style.opacity = (on && pot > 0) ? (0.25 + pot * 0.08).toFixed(2) : 0;

  // velocita animazioni in base alla potenza P1..P5 (P1 lento -> P5 veloce)
  // da spenta: giro acqua lento di mantenimento
  const lp = (on && pot > 0) ? pot : 0;
  setDur('.wflow', lp ? pv(PW.flow, lp) : 8);
  setDur('.wflow-serp', lp ? pv(PW.serp, lp) : 9);
  setDur('#fanAir', lp ? pv(PW.fanAir, lp) : 1.2);
  setDur('#fanFumi', lp ? pv(PW.fanFumi, lp) : 1.6);
  setDur('#pumpRotor', lp ? pv(PW.pump, lp) : 3.4);
  setDur('#augerMotor', lp ? pv(PW.pump, lp) * 1.1 : 2);
  setDur('.auger-screw', lp ? pv(PW.screw, lp) : 2);
  setDur('.auger-dash', lp ? pv(PW.auger, lp) : 2);
  setDur('.air-dash', lp ? pv(PW.air, lp) : 1.5);
  setDur('.smoke', lp ? pv(PW.smoke, lp) : 2);
  setDur('.gasflow', lp ? pv(PW.gas, lp) : 2);
  setDur('.flame-anim', lp ? clamp(0.35, 0.95, 1.05 - lp * 0.13) : 0.8);

  renderTiles(src);
  renderTable();
}

function showTab(t) {
  $('pan').classList.toggle('hidden', t !== 'pan');
  $('par').classList.toggle('hidden', t !== 'par');
  $('tabPan').classList.toggle('sel', t === 'pan');
  $('tabPar').classList.toggle('sel', t === 'par');
  if (t === 'par') refreshFlag();
}
async function refreshFlag() {
  try {
    const r = await fetch('../../cgi-bin/caldaia_flag.sh?on=get', { cache: 'no-store' });
    const j = await r.json();
    if (j.ok && (j.state === 'on' || j.state === 'off') && DATA && DATA.modifica !== j.state) {
      DATA.modifica = j.state;
      render();
    }
  } catch (e) { /* silenzioso */ }
}

/* ---- chart storico ---- */
function drawChart(lines) {
  const box = $('chartBox');
  const info = $('chartInfo');
  const pts = [];
  for (const l of lines) {
    const a = l.split(';');
    if (a.length < 4) continue;
    const tm = parseFloat(a[2]), set = parseFloat(a[3]);
    if (isNaN(tm) && isNaN(set)) continue;
    pts.push({ ts: a[0], tm: isNaN(tm) ? null : tm, set: isNaN(set) ? null : set });
  }
  const recent = pts.slice(-360);
  info.textContent = recent.length ? recent.length + ' campioni (ultime ' + Math.max(1, Math.round(recent.length / 60)) + ' h)' : '';
  if (recent.length < 2) {
    box.innerHTML = '<div class="chart-empty">Raccolta dati in corso… (' + recent.length + ' campione/i)</div>';
    return;
  }
  const W = 900, H = 200, L = 42, R = 12, T = 12, B = 26;
  let lo = Infinity, hi = -Infinity;
  for (const p of recent) for (const v of [p.tm, p.set]) if (v !== null) { if (v < lo) lo = v; if (v > hi) hi = v; }
  if (!isFinite(lo) || !isFinite(hi)) { box.innerHTML = '<div class="chart-empty">Nessun dato numerico</div>'; return; }
  if (hi - lo < 4) { const m = (hi + lo) / 2; lo = m - 2; hi = m + 2; }
  lo -= 1; hi += 1;
  const x = (i) => L + (W - L - R) * (i / (recent.length - 1));
  const y = (v) => T + (H - T - B) * (1 - (v - lo) / (hi - lo));
  let g = '';
  for (let k = 0; k <= 3; k++) {
    const v = lo + (hi - lo) * k / 3, yy = y(v);
    g += '<line x1="' + L + '" y1="' + yy.toFixed(1) + '" x2="' + (W - R) + '" y2="' + yy.toFixed(1) + '" stroke="#1f2c3b" stroke-width="1"/>';
    g += '<text x="' + (L - 6) + '" y="' + (yy + 4).toFixed(1) + '" text-anchor="end" font-size="13" fill="#6f8094">' + v.toFixed(1) + '°</text>';
  }
  const poly = (key, color, dash) => {
    const segs = []; let cur = [];
    recent.forEach((p, i) => {
      if (p[key] === null) { if (cur.length > 1) segs.push(cur); cur = []; return; }
      cur.push([x(i).toFixed(1), y(p[key]).toFixed(1)]);
    });
    if (cur.length > 1) segs.push(cur);
    let out = '';
    for (const sg of segs) {
      out += '<polyline fill="none" stroke="' + color + '" stroke-width="' + (dash ? '1.8' : '2.4') + '" stroke-linejoin="round" stroke-linecap="round"' + (dash ? ' stroke-dasharray="6 5"' : '') + ' points="' + sg.map(q => q[0] + ',' + q[1]).join(' ') + '"/>';
    }
    return out;
  };
  let svgBody = g + poly('set', '#ffb85a', true) + poly('tm', '#58c7ff', false);
  const last = recent[recent.length - 1];
  if (last.tm !== null) svgBody += '<circle cx="' + x(recent.length - 1).toFixed(1) + '" cy="' + y(last.tm).toFixed(1) + '" r="4" fill="#58c7ff"/>';
  const t0 = (recent[0].ts || '').slice(11, 16), t1 = (last.ts || '').slice(11, 16);
  svgBody += '<text x="' + L + '" y="' + (H - 7) + '" font-size="13" fill="#6f8094">' + esc(t0) + '</text>';
  svgBody += '<text x="' + (W - R) + '" y="' + (H - 7) + '" text-anchor="end" font-size="13" fill="#6f8094">' + esc(t1) + '</text>';
  box.innerHTML = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Storico mandata"><text x="' + L + '" y="' + (T - 1) + '" font-size="13" fill="#93a3b6">' + (last.tm !== null ? 'Tm ' + last.tm.toFixed(1) + '°C' : '') + ' · Set ' + (last.set !== null ? last.set.toFixed(1) + '°C' : '--') + '</text>' + svgBody + '</svg>';
}

async function loadChart() {
  try {
    const r = await fetch('storico.csv?t=' + Date.now(), { cache: 'no-store' });
    if (!r.ok) return;
    const txt = await r.text();
    drawChart(txt.trim().split('\n'));
  } catch (e) { /* silenzioso */ }
}

/* ---- parametri ---- */
function renderTable() {
  const vals = (DATA && DATA.vals) || {};
  const tb = $('ptbody');
  let html = '';
  for (const g of GROUPS) {
    html += '<tr class="grp"><td colspan="3">' + esc(g.t) + '</td></tr>';
    for (const [name, off, len, kind, desc] of g.rows) {
      const n = kind === 'u8' ? len : len / 2;
      const cells = [];
      for (let i = 0; i < n; i++) {
        const addr = kind === 'u8' ? off + i : off + 2 * i;
        const size = kind === 'u8' ? 1 : 2;
        const ahex = hx(addr, 4);
        const v = vals[ahex];
        const col = COLORS[i % COLORS.length];
        const sel = editing && editing.addr === ahex && editing.size === size ? ' sel' : '';
        const txt = v === undefined ? '?' : v;
        cells.push('<span class="num' + sel + '" style="color:' + col + '" data-addr="' + ahex + '" data-size="' + size + '" data-val="' + txt + '" data-name="' + esc(name) + '">' + txt + '</span>');
      }
      const nm = n > 1 ? esc(name) + ' <span class="dim">[' + n + ']</span>' : esc(name);
      html += '<tr><td>' + nm + '</td><td>' + cells.join(' · ') + '</td><td>' + esc(desc) + '</td></tr>';
    }
  }
  tb.innerHTML = html;
  tb.querySelectorAll('.num').forEach(el => el.addEventListener('click', () => clickNum(el)));
}

function clickNum(el) {
  const addr = el.dataset.addr, size = +el.dataset.size;
  if (editing && editing.addr === addr && editing.size === size) return closeEdit();
  if (DATA.modifica !== 'on') { msg('⚠ Attiva prima il flag “Abilita scrittura” qui sopra', true); return; }
  editing = { addr, size, val: el.dataset.val, name: el.dataset.name };
  $('edlab').textContent = '✏️ ' + el.dataset.name + ' (0x' + addr + ', u' + (size === 1 ? 8 : 16) + ') — attuale ' + el.dataset.val;
  const inp = $('edinp');
  inp.value = el.dataset.val;
  $('editbar').classList.add('on');
  renderTable();
  inp.focus(); inp.select();
}

function closeEdit() { editing = null; $('editbar').classList.remove('on'); renderTable(); }
async function toggleFlag() {
  if (!DATA) return;
  const cur = DATA.modifica === 'on';
  const want = cur ? 0 : 1;
  if (want && !confirm('Abilitare la scrittura dei parametri EEPROM della caldaia?')) return;
  msg(want ? 'Attivazione flag scrittura…' : 'Disattivazione flag scrittura…');
  try {
    const r = await fetch('../../cgi-bin/caldaia_flag.sh?on=' + want, { cache: 'no-store' });
    const j = await r.json();
    if (j.ok) {
      DATA.modifica = want ? 'on' : 'off';
      render();
      msg(want ? 'Scrittura abilitata (flag ON)' : 'Scrittura disabilitata (flag OFF)');
      setTimeout(load, 1500);
    } else msg('Errore: ' + (j.msg || 'sconosciuto'), true);
  } catch (e) { msg('Errore di rete: ' + e, true); }
}
function msg(t, err) {
  const m = $('msg');
  m.textContent = t || '';
  m.classList.toggle('on', !!t);
  m.classList.toggle('err', !!err);
  if (t) clearTimeout(msg._t), msg._t = setTimeout(() => { m.classList.remove('on'); msg._t = null; }, err ? 7000 : 4000);
}

async function saveEdit() {
  if (!editing) return;
  const v = parseInt($('edinp').value, 10);
  if (isNaN(v) || v < 0 || v > (editing.size === 1 ? 255 : 65535)) { msg('Valore non valido', true); return; }
  const q = 'addr=' + editing.addr + '&size=u' + (editing.size === 1 ? 8 : 16) + '&val=' + v;
  msg('Scrittura in corso… ' + editing.name + ' = ' + v);
  try {
    const r = await fetch('../../cgi-bin/caldaia_set.sh?' + q, { cache: 'no-store' });
    const j = await r.json();
    if (j.ok) { msg('Inviato: ' + editing.name + ' = ' + v + ' (aggiornamento parametri in corso…)'); closeEdit(); setTimeout(load, 5000); setTimeout(load, 12000); }
    else msg('Errore: ' + (j.msg || 'sconosciuto'), true);
  } catch (e) { msg('Errore di rete: ' + e, true); }
}
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeEdit(); if (e.key === 'Enter' && editing) saveEdit(); });

buildSections();
let tick = 0;
async function load() {
  try {
    const r = await fetch('data.json?t=' + Date.now(), { cache: 'no-store' });
    DATA = await r.json();
    render();
    if (tick % 8 === 0) loadChart();
    if (tick % 2 === 0 && !$('par').classList.contains('hidden')) refreshFlag();
    tick++;
  } catch (e) { msg('data.json non raggiungibile: ' + e, true); }
}
load(); setInterval(load, 15000);
</script>
</body>
</html>
'''

HTML = HTML.replace('__HA_DASH_URL__', os.environ.get('HA_DASHBOARD_URL', 'http://homeassistant.local:8123/caldaia-dashboard'))
HTML = HTML.replace('__PELLETS__', PELLETS)
HTML = HTML.replace('__SCREW__', SCREW)
HTML = HTML.replace('__FAN_AIR__', FAN_AIR)
HTML = HTML.replace('__FAN_FUMI__', FAN_FUMI)
HTML = HTML.replace('__PUMP__', PUMP)
HTML = HTML.replace('__AUGER__', AUGER)
html = HTML.replace('/*__DATA__*/', data_js)
out = os.path.join(HERE, 'site', 'index.html')
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, 'w', encoding='utf-8', newline='\n').write(html)
print('scritto', out, len(html), 'byte')
