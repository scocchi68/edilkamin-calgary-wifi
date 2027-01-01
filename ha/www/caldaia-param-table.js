const COLORS = ['#e53935', '#fb8c00', '#8e24aa', '#1e88e5', '#43a047'];
const GROUPS = [
  { t: 'Combustione · aria · potenza', rows: [
    ['Air P1…P5 (g/s)', 0x30, 5, 'u8', 'portata ventola fumi obiettivo per potenza'],
    ['Air 1Low…5Low', 0xC6, 5, 'u8', "ventola al limite basso dell'autoregolazione"],
    ['Air 1High…5High', 0xCB, 5, 'u8', "ventola al limite alto dell'autoregolazione"],
    ['F.smoke OFF', 0x37, 1, 'u8', 'ventola in spegnimento'],
    ['PASCAL P1…P5 (Pa)', 0xD0, 10, 'u16', 'depressione obiettivo in camera per potenza'],
    ['PASCAL clock / caldo', 0xDB, 2, 'u8', 'riferimenti bassi'],
    ['AC min / max (Pa)', 0xDD, 4, 'u16', 'finestra pressione in accensione (allarme flusso aria fuori)'],
    ['Temp Test 1…5 (°C)', 0xBB, 10, 'u16', 'soglie temperatura della regolazione automatica'],
    ['Time Reg.', 0xC5, 1, 'u8', 'intervallo di regolazione (s)'],
    ['Pellet P1…P5 (%)', 0x95, 10, 'u16', 'pellet nominale per potenza (×10: 180 = 18,0 %)'],
    ['Pellet AC / AR / PW (%)', 0x9F, 6, 'u16', 'accensione / autoregolazione / pre-warm (×10)'],
    ['Pellet P1L…P5L (%)', 0xA5, 10, 'u16', 'pellet minimo autoregolazione (×10)'],
    ['Pellet P1H…P5H (%)', 0xAF, 10, 'u16', 'pellet massimo autoregolazione (×10)'],
    ['Coclea MAX (%)', 0xB9, 2, 'u16', 'limite massimo coclea (×10: 850 = 85%)'],
    ['Wash Timer 1…5 (s)', 0x104, 10, 'u16', 'intervallo wash per potenza (s: 1200/1200/900/900/600 = 20/20/15/15/10 min)'],
    ['Wash Time 1…5 (s)', 0x10E, 5, 'u8', 'durata wash per potenza (s)'],
    ['Plus 1…5 timer (s)', 0x113, 10, 'u16', 'intervallo Plus (s: 1800 = 30 min)'],
    ['Plus 1…5 time (s)', 0x11D, 10, 'u16', 'durata impulso Plus (s)'],
    ['Delta P2…P5', 0x139, 8, 'u16', 'isteresi di cambio potenza (×10 °C)'],
  ]},
  { t: 'Accensione · spegnimento · protezioni', rows: [
    ['Delta S. / T.Start / T.Stop', 0x23, 6, 'u16', 'soglie di bilanciamento, avvio, arresto (°C)'],
    ['T.max E.', 0xE2, 2, 'u16', 'limite massimo'],
    ['WARMUP TIME', 0x154, 1, 'u8', 'durata riscaldamento iniziale (min)'],
    ['TIME UP / DN POWER', 0x155, 2, 'u8', 'tempi di salita/discesa potenza (s)'],
    ['TIMEOUT ECO', 0x14A, 1, 'u8', 'timeout funzione ECO (s)'],
    ['Time Fan OFF', 0x14B, 2, 'u16', 'post-ventilazione allo spegnimento (s)'],
    ['START PUMP / STOP PUMP', 0x141, 4, 'u16', 'consenso circolatore (×10 °C)'],
    ['LOAD 2°C T.MAX / TIME', 0x150, 4, 'u16', 'caricamento coclea 2 (×10 °C / s)'],
    ['COCLEA 2 WORK', 0x157, 1, 'u8', 'lavoro coclea 2 (%)'],
    ['Corrente Min / Max', 0x160, 4, 'u16', 'protezione motoriduttore coclea'],
    ['Brake Time', 0x165, 1, 'u8', 'freno coclea (Calgary)'],
    ["Door open / T.MAX H2O (90)", 0x12F, 1, 'u8', "90: Door open 90 % oppure T.MAX H2O 90 °C (da verificare)"],
    ["Load Pel (s)", 0x133, 1, 'u8', "carico pellet in accensione (45 s)"],
    ["AC Final Wash (s)", 0x135, 1, 'u8', "lavaggio finale accensione (60 s)"],
    ["Clock CLR / Time Go C1", 0x138, 1, 'u8', "15 (da verificare: Clock CLR Time 15 h / Time Go C1)"],
    ["CO CLIMA DELTA (°C)", 0x145, 1, 'u8', "delta clima (2 °C)"],
    ["Param 0x0146", 0x146, 1, 'u8', "100 (da identificare: cambia 100↔90)"],
    ["Param 0x0148", 0x148, 1, 'u8', "0 (da identificare: cambia 0→10→20)"],
    ["STOP ECO.T.", 0x14D, 1, 'u8', "flag: 0 = OFF, 1 = ON (STOP ECO.T. era OFF)"],
    ["BUZZER", 0x14E, 1, 'u8', "flag: 1 = ON, 0 = OFF"],
    ["Flag 0x014F", 0x14F, 1, 'u8', "flag ON (Comfort clima / RGS.RIVA? da verificare)"],

    ['Riserva pellet', 0x137, 1, 'u8', 'contabile scheda (kg)'],
    ['Serv.UTE', 0xE4, 2, 'u16', 'servizio utente (kg)'],
    ['0x016A', 0x16A, 1, 'u8', "termostato esterno disattivato → serve per l'ON seriale (1=abilitato)"],
  ]},
];

const hx = (n, w) => n.toString(16).toUpperCase().padStart(w, '0');

class CaldaiaParamTable extends HTMLElement {
  constructor() { super(); this.attachShadow({ mode: 'open' }); this._editing = null; this._lastKey = ''; this._msg = ''; this._mustRender = false; }
  setConfig(cfg) { this._cfg = cfg || {}; }
  getGridOptions() { return { columns: 12, rows: 'auto' }; }
  _key() {
    const st = this._hass.states['sensor.caldaia_parametri'];
    const flag = this._hass.states['input_boolean.caldaia_modifica_abilitata'];
    return JSON.stringify([st ? st.attributes.vals : null, flag ? flag.state : null, this._editing, this._msg]);
  }
  set hass(h) {
    this._hass = h;
    if (this._editing && !this._mustRender) return;
    this._mustRender = false;
    const key = this._key();
    if (key !== this._lastKey) { this._lastKey = key; this._render(); }
  }
  _options() {
    const sel = this._hass.states['input_select.caldaia_parametro'];
    const opts = sel && sel.attributes && sel.attributes.options ? sel.attributes.options : [];
    const map = {};
    for (const o of opts) {
      const m = /\(0x([0-9A-Fa-f]{4}),\s*(u8|u16)\)/.exec(o);
      if (m) map[m[1].toUpperCase() + '_' + (m[2] === 'u8' ? 1 : 2)] = o;
    }
    return map;
  }
  _render() {
    const st = this._hass.states['sensor.caldaia_parametri'];
    const vals = st && st.attributes ? st.attributes.vals : null;
    const flagOn = this._hass.states['input_boolean.caldaia_modifica_abilitata']?.state === 'on';
    const ed = this._editing;
    let html = `<style>
      :host { display:block; width:100%; }
      .wrap { background: #121418; color: var(--primary-text-color, #e8e8e8);
              border-radius: var(--ha-card-border-radius, 12px); padding: 10px 12px;
              border: 1px solid rgba(255,255,255,.12); width:100%; box-sizing:border-box;
              box-shadow: 0 2px 10px rgba(0,0,0,.45); }
      .head { display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; margin-bottom:6px; }
      .title { font-size:15px; font-weight:600; }
      .flagbox { display:flex; align-items:center; gap:6px; font-size:13px; padding:2px 8px; border-radius:16px;
                 border:1px solid var(--divider-color,#555); }
      .flagbox.on { border-color:#43a047; }
      .flagbox input { width:34px; height:18px; accent-color:#43a047; cursor:pointer; }
      table { width:100%; border-collapse:collapse; font-size:13px; table-layout:fixed; }
      th, td { border:1px solid rgba(255,255,255,.14); padding:4px 6px; vertical-align:top; word-wrap:break-word; }
      tbody tr:nth-child(even) td { background: rgba(255,255,255,.025); }
      th { text-align:left; }
      th.c1 { width:12%; } th.c2 { width:12%; } th.c3 { width:14%; } th.c4 { width:21%; } th.c5 { width:12%; } th.c6 { width:29%; }
      code { background:rgba(127,127,127,.18); padding:1px 4px; border-radius:4px; font-size:12px; }
      .num { cursor:pointer; padding:0 3px; border-bottom:1px dotted currentColor; border-radius:3px; }
      .num:hover { background:rgba(255,255,255,.15); }
      .num.sel { animation: blink 0.9s infinite; background:rgba(229,57,53,.35); border:1px solid #e53935; border-radius:4px; font-weight:700; }
      @keyframes blink { 0%,100% { background:rgba(229,57,53,.45); } 50% { background:rgba(229,57,53,.05); } }
      .editbar { display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin:6px 0 8px; padding:6px 10px;
                 border:2px solid #e53935; border-radius:8px;
                 background: var(--ha-card-background, var(--card-background-color, #1b1b1f));
                 box-shadow: 0 2px 10px rgba(0,0,0,.5); position: sticky; top: 6px; z-index: 10;
                 animation: blinkborder 1.2s infinite; font-size:14px; }
      @keyframes blinkborder { 0%,100% { border-color:#e53935; } 50% { border-color:rgba(229,57,53,.3); } }
      .inp { width:90px; font-size:15px; border:2px solid #e53935; border-radius:6px; padding:2px 5px; background:transparent; color:inherit; }
      .btn { cursor:pointer; font-size:14px; border:2px solid #e53935; border-radius:6px; background:rgba(229,57,53,.15); color:inherit; padding:2px 8px; }
      .msg { color:#e53935; font-size:14px; margin:4px 0; }
      .warn { color:#e53935; font-size:12px; margin:2px 0 6px; }
    </style><div class="wrap">`;
    html += `<div class="head"><span class="title">Parametri caldaia (EEPROM) · clicca un numero per modificarlo</span>
      <span style="display:flex;gap:8px;align-items:center"><button class="btn csv" title="Scarica tutti i parametri in un file CSV">⬇ Salva CSV</button>
      <label class="flagbox${flagOn ? ' on' : ''}">Abilita modifica (sicurezza) <input type="checkbox" ${flagOn ? 'checked' : ''}></label></span></div>`;
    if (this._msg) html += `<div class="msg">${this._msg}</div>`;
    if (ed) {
      html += `<div class="editbar"><span>✏️ <b>${ed.label}</b> <code>0x${ed.addr}</code> — valore attuale <b>${ed.val}</b></span>
        <input class="inp" type="number" min="0" max="${ed.size === 1 ? 255 : 65535}" value="${ed.val}">
        <button class="btn save">💾 Aggiorna</button><button class="btn cancel">✕</button></div>`;
    }
    if (!vals) { html += `<div class="msg">Dati parametri non ancora disponibili (sensor.caldaia_parametri).</div></div>`; this.shadowRoot.innerHTML = html; return; }
    html += '<table><thead><tr><th class="c1">Parametro</th><th class="c2">Lettura ASCII</th><th class="c3">Valore (decimale · clicca per modificare)</th><th class="c4">Scrittura ASCII</th><th class="c5">Valore scritto (decimale)</th><th class="c6">A cosa serve</th></tr></thead><tbody>';
    for (const g of GROUPS) {
      html += `<tr><td colspan="6" style="font-weight:600;background:rgba(255,255,255,.09)">${g.t}</td></tr>`;
      for (const [name, off, len, kind, desc] of g.rows) {
        const n = kind === 'u8' ? len : len / 2;
        const rd = `@E${hx(off, 4)}RB${hx(len, 2)}!!`;
        let dec = [], dec2 = [], wr = `<code>@E${hx(off, 4)}WB${hx(len, 2)}</code>`;
        for (let i = 0; i < n; i++) {
          const addr = kind === 'u8' ? off + i : off + 2 * i;
          const size = kind === 'u8' ? 1 : 2;
          const ahex = hx(addr, 4);
          const v = vals[ahex];
          const col = COLORS[i] || COLORS[4];
          if (v === undefined) { dec.push('<span>—</span>'); continue; }
          const bytesHex = size === 1 ? hx(v, 2) : hx(v & 0xFF, 2) + hx((v >> 8) & 0xFF, 2);
          wr += `<span style="color:${col};font-family:monospace">${bytesHex}</span>`;
          const isSel = ed && ed.addr === ahex && ed.size === size;
          dec.push(`<span class="num${isSel ? ' sel' : ''}" style="color:${col}" data-addr="${ahex}" data-size="${size}" data-val="${v}">${v}</span>`);
          dec2.push(`<span style="color:${col}">${v}</span>`);
        }
        html += `<tr><td>${name} <code>0x${hx(off, 4)}</code></td><td><code>${rd}</code></td><td>${dec.join(' · ')}</td><td>${wr} <code>!!</code></td><td>${dec2.join(' · ')}</td><td>${desc}</td></tr>`;
      }
    }
    html += '</tbody></table></div>';
    this.shadowRoot.innerHTML = html;
    this.shadowRoot.querySelectorAll('.num').forEach(el => el.addEventListener('click', () => this._clickNum(el, flagOn)));
    const cb = this.shadowRoot.querySelector('.flagbox input');
    if (cb) cb.addEventListener('change', () => { this._hass.callService('input_boolean', 'toggle', { entity_id: 'input_boolean.caldaia_modifica_abilitata' }); });
    const csvb = this.shadowRoot.querySelector('.csv');
    if (csvb) csvb.addEventListener('click', () => this._exportCsv(vals));
    const inp = this.shadowRoot.querySelector('.inp');
    if (inp) { inp.focus(); inp.select(); inp.addEventListener('keydown', (ev) => { if (ev.key === 'Enter') this._save(); }); }
    const s = this.shadowRoot.querySelector('.save'); if (s) s.addEventListener('click', () => this._save());
    const c = this.shadowRoot.querySelector('.cancel'); if (c) c.addEventListener('click', () => { this._editing = null; this._msg = ''; this._forceRender(); });
  }
  _exportCsv(vals) {
    if (!vals) return;
    const rows = [['timestamp', 'gruppo', 'parametro', 'offset', 'tipo', 'indice', 'valore', 'hex']];
    const ts = new Date().toISOString();
    for (const g of GROUPS) for (const [name, off, len, kind, desc] of g.rows) {
      const n = kind === 'u8' ? len : len / 2;
      const nm = name.replace(/\s*\([^)]*\)\s*$/, '');
      for (let i = 0; i < n; i++) {
        const addr = kind === 'u8' ? off + i : off + 2 * i;
        const size = kind === 'u8' ? 1 : 2;
        const ahex = hx(addr, 4);
        const v = vals[ahex];
        const bh = v === undefined ? '' : (size === 1 ? hx(v, 2) : hx(v & 0xFF, 2) + hx((v >> 8) & 0xFF, 2));
        rows.push([ts, g.t, n > 1 ? nm + ' [' + (i + 1) + ']' : nm, '0x' + ahex, kind, i + 1, v === undefined ? '' : v, bh]);
      }
    }
    const csv = rows.map(r => r.map(x => '"' + String(x).replace(/"/g, '""') + '"').join(';')).join('\n');
    const d = new Date();
    const fn = 'parametri_caldaia_' + d.getFullYear() + ('0' + (d.getMonth() + 1)).slice(-2) + ('0' + d.getDate()).slice(-2) + '_' +
      ('0' + d.getHours()).slice(-2) + ('0' + d.getMinutes()).slice(-2) + '.csv';
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = fn; document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
  _clickNum(el, flagOn) {
    const size = parseInt(el.dataset.size, 10);
    const ahex = el.dataset.addr;
    if (this._editing && this._editing.addr === ahex && this._editing.size === size) { this._editing = null; this._forceRender(); return; }
    if (!flagOn) { this._editing = null; this._msg = '⚠ Attiva prima il flag "Abilita modifica (sicurezza)"'; this._forceRender(); return; }
    const opt = this._options()[ahex + '_' + size];
    this._editing = { addr: ahex, size: size, val: el.dataset.val, opt: opt || '', label: (opt || ahex).replace(/\s*\(0x[0-9A-Fa-f]+,.*$/, '') };
    this._msg = '';
    this._forceRender();
  }
  _save() {
    const inp = this.shadowRoot.querySelector('.inp');
    if (!inp || !this._editing) return;
    const v = parseInt(inp.value, 10);
    const ed = this._editing;
    if (isNaN(v) || v < 0 || v > (ed.size === 1 ? 255 : 65535)) { this._msg = 'Valore non valido'; this._forceRender(); return; }
    if (!ed.opt) { this._msg = 'Parametro non trovato nella lista'; this._forceRender(); return; }
    this._editing = null;
    this._msg = `Scrittura ${ed.opt} = ${v} …`;
    this._forceRender();
    this._hass.callService('script', 'caldaia_scrivi_diretto', { parametro: ed.opt, valore: v })
      .then(() => {
        this._msg = `Inviato: ${ed.opt} = ${v} (verifica e aggiornamento in corso…)`;
        this._forceRender();
        setTimeout(() => { if (this._msg.startsWith('Inviato:')) { this._msg = ''; this._forceRender(); } }, 12000);
      })
      .catch((e) => { this._msg = 'Errore: ' + e; this._forceRender(); });
  }
  _forceRender() { this._mustRender = true; this._render(); this._lastKey = this._key(); this._mustRender = false; }
}
customElements.define('caldaia-param-table', CaldaiaParamTable);
window.customCards = window.customCards || [];
if (!window.customCards.find((c) => c.type === 'caldaia-param-table')) {
  window.customCards.push({ type: 'caldaia-param-table', name: 'Caldaia Parametri (editabile)', description: 'Tabella parametri EEPROM con modifica inline' });
}
