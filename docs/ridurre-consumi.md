# Ridurre il consumo di pellet — metodo

## La regola che evita di sbagliare

Consumo in kg/h **da solo non significa niente**: se abbassi il pellet e la casa
resta fredda, hai solo peggiorato il comfort.

La metrica giusta è:

```
kg/h  ÷  ΔT acqua        oppure        kg inseriti ÷ kWh erogati
```

Oppure, più semplice e più onesto: **kg al giorno a parità di temperatura
interna**. Se scendi di pellet e la casa scende di 1 °C, non hai risparmiato:
hai solo scaldato meno.

---

## Cosa dice la tua tabella parametri

Tre cose che cambiano l'approccio:

1. **`Temp Auto reg = ON`**
   Con l'autoregolazione attiva, i valori `Pellet P1…P5` sono solo il
   *nominale*: la scheda si muove tra **`P1L…P5L` (minimo)** e
   **`P1H…P5H` (massimo)** per raggiungere gli obiettivi di temperatura fumi.

   → Per consumare meno non tocchi `P`, tocchi **`L`** (il minimo) e
   **`Temp Test 1…5`** (gli obiettivi).

2. **`Temp Test 1…5`** = 110 / 150 / 150 / 175 / 210 °C
   Sono la temperatura fumi che la scheda cerca di mantenere per ogni potenza.
   **Sono la leva più diretta sul consumo**: abbassarli riduce il pellet.

3. **`Delta P2…P5` = 2 °C**
   Isteresi per cambiare potenza. Alzarla (es. 4 °C) fa cambiare potenza meno
   spesso → meno transizioni → meno sprechi, a costo di un po' di oscillazione.

---

## Accensioni a caldo: warmup e anti-ciclo (implementato in HA)

La scheda **LX64 non ha una "partenza a caldo"**: a ogni ON ripete la sequenza di
accensione (carico pellet 45 s → fasi AC/AR/PW → **WARMUP**). `WARMUP TIME` è un
timer fisso (default 10 min) in cui la caldaia resta a P5/Pellet PW (55% ≈ 4,2 kg/h):
**~0,7 kg di pellet per il solo warmup**, contro ~0,25 kg utili a P1 (1,5 kg/h).
Quando l'acqua è già calda (dopo uno spegnimento recente) quel warmup lungo è
inutile. Esempio reale: 8 accensioni in un giorno su 17 kg totali → ~3–4 kg spesi
in warmup.

Cosa fa Home Assistant (tutto reversibile, nessuna modifica ad aria/pellet/combustione):

- **Warmup dinamico** (`ha/scripts/caldaia_warmup.py`): prima dell'ON legge la
  mandata `Tm` dalla scheda (0x021E); se `Tm ≥ 55 °C` (`input_number.caldaia_warmup_soglia`)
  scrive `WARMUP TIME = 4 min` (`input_number.caldaia_warmup_caldo`), altrimenti
  resta **10 min**; dopo lo spegnimento riporta 10 min. Scrittura verificata in
  rilettura, fail-safe su 10 min, log in `/config/scripts/caldaia_warmup.log`,
  sensore `sensor.caldaia_warmup`. Si disattiva con
  `input_boolean.caldaia_warmup_dinamico = off`.
- **Grazia di spegnimento breve** (90 s, stop immediato se `Tm ≥ 66 °C`, cioè
  set+2): quando i 3 cronotermostati vanno tutti off la caldaia aspetta solo
  pochi secondi (per assorbire i brevi off/on dei crono), poi si spegne; con
  8 minuti di attesa, a valvole chiuse, l'acqua saliva troppo a vuoto.
- **Limiti**: il warmup ridotto si usa solo con acqua calda (fumi già caldi);
  a freddo resta il valore di stabilizzazione di 10 min. Non è un parametro di
  combustione e non cambia la sicurezza (termostato 90 °C, termocoppia, pressostato
  restano attivi).

> **Attenzione alla modalità**: con il controllo ON/OFF via seriale/HA la caldaia
> deve stare in **MODULA POTENZE** (flag `0x0016=0`, display `Tm / Set` acqua).
> In **CLIMA COMFORT** (`0x0016=1`, display `Air --°C / Set 20°C`) l'obiettivo è
> la temperatura ambiente dal radiocomando: se manca il segnale (`Air --°C`) la
> scheda resta in **P1** e i termosifoni sono tiepidi (verificato 01/01/2027).
> Vedi [`mappa-eeprom.md`](mappa-eeprom.md).

---

## Tre livelli di intervento

### Livello A — gratis, sicuro, il più redditizio

| Intervento | Effetto indicativo |
|---|---|
| Pulizia scambiatori e canale fumi | 5–15 % |
| Pellet di qualità (basso umido, A1) | 5–10 % |
| Set point acqua 70 → 62-65 °C | 3–5 % |
| Programmazione oraria (crono) invece di h24 | 10–20 % |
| Eliminare i cicli brevi on/off | 3–8 % |

> Nota sul set acqua: abbassarlo a 62–64 °C fa risparmiare solo se la casa resta
> calda. Con la regolazione a gradini (Delta P 2 °C) l'acqua si assesta 2–3 °C
> **sotto** il set: con Set 64 l'acqua resta ~61 °C e, con zona giorno e notte
> aperte, i termosifoni restano tiepidi. Per avere ~64 °C reali serve **Set 67–68 °C**
> (verificato 01/01/2027: con Set 64 → Tm oscillante 59–63 °C, media 61 °C).

Nessun rischio, nessuna modifica ai parametri. **Se la caldaia è sporca, questo
vale più di tutto il resto messo insieme.**

### Livello B — parametri, rischio basso

- **`Temp Test 1…5`**: abbassa di 5–10 °C alla volta, una potenza per volta
- **`P1L…P5L`**: abbassa di 2–3 punti
- **`Delta P2…P5`**: porta a 3–4 °C

Dopo ogni modifica: **2 ore di funzionamento a potenza fissa**, poi misura.
Una modifica alla volta, altrimenti non sai cosa ha funzionato.

### Livello C — combustione, rischio alto

`Pellet P1…P5`, `Air P1…P5`, `PASCAL P1…P5`.

Qui si tocca il rapporto aria/combustibile. **Non farlo senza un analizzatore
fumi**: senza O₂ e CO stai lavorando alla cieca, e il modo tipico di sbagliare
è ridurre il pellet senza ridurre l'aria → combustione incompleta → più CO,
più fuliggine, scambiatori che si sporcano prima, e alla fine **consumi di più
per kWh erogato**.

---

## Il test A/B, in pratica

1. potenza fissa (es. P3), acqua a 65 °C, 2 ore
2. pesa il pellet prima e dopo → kg/h **e** ΔT acqua
3. annota temperatura fumi media e aspetto della cenere
4. cambia **un solo** parametro
5. ripeti nelle stesse condizioni (stessa temperatura esterna, stesso pellet)

Senza questa disciplina i numeri sono rumore.

---

## Come capire se hai esagerato

| Segnale | Significato |
|---|---|
| fumi sotto ~90-100 °C in regime | combustione incompleta, CO alto |
| fiamma "corta" e arancione scuro | poco comburente o troppo pellet |
| cenere nera o agglomerata | combustione incompleta |
| crogiolo che si riempie | pellet in eccesso |
| fumi sopra ~200 °C in P1-P3 | troppa aria, calore buttato nel camino |
| vetro che si annerisce in fretta | rapporto aria/pellet sbagliato |

La cenere è il tuo analizzatore fumi gratuito: **grigio chiaro e farinosa** =
buona combustione. **Nera o a grumi** = male.

---

## Numeri realistici

- parametri, impianto ben tarato: **0–3 %**
- parametri, impianto mal tarato: **3–8 %**, ma solo con analizzatore
- manutenzione + pellet + programmazione: **15–30 %** su una stagione

Chi promette il 30 % cambiando i parametri vende fumo. Il risparmio vero sta
nel livello A, e richiede zero rischio.
