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

## Tre livelli di intervento

### Livello A — gratis, sicuro, il più redditizio

| Intervento | Effetto indicativo |
|---|---|
| Pulizia scambiatori e canale fumi | 5–15 % |
| Pellet di qualità (basso umido, A1) | 5–10 % |
| Set point acqua 70 → 62-65 °C | 3–5 % |
| Programmazione oraria (crono) invece di h24 | 10–20 % |
| Eliminare i cicli brevi on/off | 3–8 % |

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
