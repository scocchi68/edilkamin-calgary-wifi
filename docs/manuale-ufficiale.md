# Manuale ufficiale Calgary / Orlando — estratti utili

## Il documento

**Edilkamin — CALGARY / ORLANDO, caldaie a pellet**
Manuale di installazione, uso e manutenzione — 200 pagine, multilingua
(IT, EN, DE, FR, ES, PT, PL, LT…).

PDF ufficiale (scaricabile senza registrazione, verificato):

```
https://schede-tecniche.it/schede-tecniche-caldaie/EDILKAMIN-scheda-tecnica-caldaie-pellet-CALGARY-ORLANDO.pdf
```

Copia locale estratta in testo: `%TEMP%\calgary.txt` (rigenerabile).

### Cosa NON esiste pubblicamente

Il **manuale service / tecnico CAT** (quello con la tabella dei parametri
P1…Pn, le curve coclea/ventola e le procedure di taratura) **non è
distribuito al pubblico**: Edilkamin lo dà solo ai Centri Assistenza
Tecnica autorizzati. Quello che si trova online è il manuale
installazione/uso/manutenzione, che è comunque molto utile.

---

## Il dato più importante: la "porta seriale" — versione corretta (29/12/2026)

> ⚠️ **Correzione**: il DB9 `SERIALE` **non è solo un contatto**. Sulla
> scheda riceve **9 fili dal connettore 10 pin `CONSOLLE`**; i pin 5-6 in
> corto accendono la caldaia (~15 s) ma il **pin 2** è il candidato per la
> linea dati (osservazione empirica; misura vera con oscilloscopio
> ancora da rifare). Il testo sotto riporta la lettura del solo manuale
> utente, che descrive la funzione "contatto pulito" del cavo 640560.

Dal manuale Calgary, pag. 5:

> **PORTA SERIALE** — Sull'uscita seriale RS232 (posta sulla scheda
> elettronica) con apposito cavetto cod. 640560 è possibile far installare
> dal CAT un optional per il controllo delle accensioni e spegnimenti,
> es. combinatore telefonico, termostato ambiente.

Dal manuale **BERING PLUS** (stessa famiglia elettronica), che finalmente
spiega il comportamento reale:

> **FUNZIONE ATTIVAZIONE REMOTA (porta AUX)**
> Per mezzo di un apposito cavo di collegamento (cod. 640560) è possibile
> accendere/spegnere la caldaia utilizzando un dispositivo remoto quale un
> attivatore telefonico GSM, un termostato ambiente, una valvola a zone, o
> comunque di un dispositivo con **contatto pulito** avente la seguente logica:
> **Contatto aperto = caldaia spenta / Contatto chiuso = caldaia accesa**
> L'attivazione e la disattivazione avviene con **10"** di ritardo dal
> trasferimento dell'ultimo comando.

**Conclusione**: quella presa è un **ingresso a contatto pulito**, non una
porta di comunicazione. È esattamente il motivo per cui ci è collegato il
cronotermostato. Non ci si ricavano dati.

Il cavo 640560 è in vendita come "câble de raccordement bleu pour
thermostats d'ambiance", circa 23 €.

---

## Cosa c'è davvero sulla scheda (schema elettrico, pag. 27)

Il diagramma elenca, tra gli altri:

| Connettore | Funzione |
|---|---|
| `RS232 socket` | la presa a contatto pulito di cui sopra (cavo 640560) |
| **`bus 485 socket`** | **bus RS485 a 2 fili** ← la porta dei dati |
| `consolle` | presa bipolare per pannello grafico esterno / Domoklima |
| `boiler probe` | sonda boiler (opzionale) |
| `water outlet probe` | sonda mandata acqua |
| `ACS request probe` | sonda richiesta acqua sanitaria |
| `Vacuum gauge` | vacuometro / sensore di pressione in camera di combustione |
| `RPM smoke` | giri estrattore fumi |
| `RPM Screw 1 / 2` | giri coclea 1 e 2 |
| `Thermocouple` | termocoppia fumi |
| `Smoke expulsion motor`, `Screw 1/2`, `RES ignition element`, `Outlet pump`, `Boiler circulator` | attuatori |
| `battery CR 2032` | batteria tampone |

Da qui: la porta per i dati è la **485**, oppure il **bus della consolle**
(presa bipolare) se si vuole tentare quella strada.

---

## Dati tecnici (pag. 6)

| | Calgary | Orlando |
|---|---|---|
| Potenza nominale | 24 kW | 32,3 kW |
| Rendimento | ~91,9 % | ~91,2 % |
| CO al 13% O₂ | 0,013 % | 0,013 % |
| Temperatura fumi | 97 °C | 142 °C |
| Tiraggio minimo | 12 / 5 Pa | 12 / 5 Pa |
| Consumo pellet | 1,5 – 5,4 kg/h | 2,2 – 7,4 kg/h |
| Serbatoio | 100 kg | 100 kg |
| Pressione max / esercizio | 3 / 1,5 bar | 3 / 1,5 bar |
| Assorbimento medio / accensione | 150 / 400 W | 150 / 400 W |

Questi sono i valori di riferimento per capire se la caldaia "fa quello che
deve": consumo 1,5–5,4 kg/h è il range entro cui dovrebbe stare.

---

## Codici di segnalazione (pag. 20-21)

| # | Display | Significato |
|---|---|---|
| 1 | `PTC H2O_GUASTA` | sonda temperatura acqua guasta/scollegata |
| 2 | `Verifica/estratt.` | anomalia giri estrattore fumi |
| 3 | `Stop/Fiamma` | crollo temperatura fumi (mancanza fiamma) |
| 4 | `BloccoAF/NO Avvio` | nessuna fiamma entro 15 min |
| 5 | `Mancata/Energia` | mancanza corrente (non è un guasto) |
| 6 | `Guasto/TC` | termocoppia guasta o scollegata |
| 7 | `T fumi/alta` | sovratemperatura fumi |
| 8 | `ALLARM TEMP H2O` | acqua oltre 90 °C |
| 9 | `Verifica/Tlu. aria` | flusso aria comburente insufficiente |
| 10 | `Verifica_In aria` | valore in Pascal oltre soglia "AC max PA" |
| 11 | `FERMO T - COCLEA 1` | coclea 1 gira quando dovrebbe essere ferma |
| 12 | `FERMO G - COCLEA 1` | motoriduttore 1 bloccato/guasto |
| 13 | `FERMO G - COCLEA 2` | motoriduttore 2 bloccato/guasto |
| 14 | `Control. Batteria` | batteria tampone CR2032 da sostituire |
| 15 | `WARMING LOADER 2` | sonda coclea 2 legge temperatura alta |
| 16 | `No link/NTC CO.2` | sonda temperatura coclea 2 guasta |

Per il tuo obiettivo (combustione e flusso d'aria) i più interessanti sono
**2** (giri estrattore), **7** (temperatura fumi) e **9/10** (flusso aria):
sono esattamente i parametri che il sistema Leonardo® usa per correggere
la combustione.

---

## Sicurezza

**TERMOCOPPIA** — sullo scarico fumi, rileva la temperatura e governa le fasi.
**VACUOMETRO** — sensore elettronico di pressione sull'estrattore fumi: misura
la depressione in camera di combustione rispetto all'ambiente.
**TERMOSTATO DI SICUREZZA ACQUA** — blocca il caricamento pellet e spegne.
**TERMOSTATO DI SICUREZZA SERBATOIO** — idem, sul sistema di caricamento.

Tutti a riarmo manuale: non vanno mai bypassati.

---

## Impatti sul progetto

1. **Dimentica l'idea "leggo i parametri dal DB9"**: quel connettore è un
   contatto. Al massimo ti dà on/off (che hai già col TA).
2. **La 485 resta l'unica porta dati ragionevole.** Va interrogata.
3. **Presa bipolare consolle/Domoklima**: seconda candidata, ma è un bus
   proprietario Edilkamin → molto più lavoro.
4. **Menu service**: non è documentato nel manuale pubblico. Le voci
   (parametri pellet, soglie, curva ventola) si vedono solo con accesso CAT.
