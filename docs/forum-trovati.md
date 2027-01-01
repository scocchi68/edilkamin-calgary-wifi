# Cosa ho trovato nei forum

Ricerca fatta il 01/12/2026 su: stufapellet.forumcommunity.net (IT),
solarweb.net (ES), BricoZone (BE), più siti tecnici collegati.

---

## 1. stufapellet.forumcommunity.net — sezione EDILKAMIN

È **il** forum italiano di riferimento: 3.473 discussioni nella sola sezione
Edilkamin.

```
https://stufapellet.forumcommunity.net/?f=1918034
```

Discussioni che ci riguardano:

| Discussione | Perché è utile |
|---|---|
| **"Seriale OTTAWA questo mistero"** | **piedinatura del connettore**: si ponticellano i **pin 6-2** oppure **5-6** |
| **"Accensione da remoto via RS-232"** (Simpaty/Funny, 17 risposte) | il caso più vicino al nostro |
| "Parametri in francese Edilkamin" (7 risposte) | tabelle parametri |
| "Elenco allarmi Edilkamin" | codici allarme |
| "Edilkamin caldaia bloccata in P1" | conferma: "ponticellare i pin 5 e 6 → si accende dopo ~15 s" |

**Nota**: le discussioni si leggono solo da utente registrato (la
registrazione è gratuita). Da non loggato si vede solo l'elenco.

### La scoperta più concreta

Dal thread "Seriale OTTAWA questo mistero":

> "prova prima col pin 6 e 2 e poi col 5 e 6 — la tua stufa non è una ottawa
> e se il cavo è quello i pin sono 6 e 2"

Dal thread "Edilkamin caldaia bloccata in P1":

> "se provi a ponticellare i pin 5 e 6 deve accendersi… impiega circa una
> quindicina di secondi"

Quindi il connettore dietro **non è una seriale**: è un **contatto pulito su
due pin del DB9** (5-6 oppure 2-6 a seconda del modello). È esattamente il
cavo cod. 640560, che costa ~20 €.

**Test sicuro**: con la caldaia in stand-by, chiudi per un attimo i pin 5 e 6
con un cacciavite o un ponticello. Se dopo ~15 s parte, hai confermato.

---

## 2. solarweb.net (ES) — "Parametros Edilkamin"

```
https://www.solarweb.net/forosolar/edilkamin/36764-parametros-edilkamin.html
```

72 messaggi, la fonte più densa di informazioni sul menu tecnico.

### Cose concrete

1. **La password del menu protetto è `C7`** — riportata da più utenti:
   > "he conseguido la clave para el menú protegido es **C7**"
   > "Efectivamente es c7!!"
   Vale per la famiglia **Micronova**.
2. Su un altro modello (Meg) il "menu setup" è **`-13`**.

   > **CONFERMATO SUL CAMPO (01/12/2026)**: sulla Calgary con scheda LX64
   > la password del menu protetto è **`-13`**. `C7` non vale su questa
   > scheda.
3. **Menu 8 = regolazione caduta pellet**, da −9 a +9. E questo è un menu
   **utente**, non service:
   > "Para regular el pellet el menu es el 8. Le das a entrar y ahí puedes
   > modificar la caída de −9 a 9."
   Il default di fabbrica è `00`. Valori negativi = meno pellet.
4. **Le schede Edilkamin sono di tre famiglie**: *Micronova*, *LX33*, *LX64*.
   La tua è LX64.
5. Un utente aveva condiviso un file `parametros edilkamin.xls` (link morto)
   con parametri di varie stufe e caldaie in italiano.

### Il monito (da un tecnico del forum)

> "Os ruego que penséis mucho cuando modifiquéis cualquier parámetro, os
> podéis jugar la estufa y lo que es peor, provocar un incendio."

---

## 3. eclipse95.altervista.org — tabella parametri completa

```
http://eclipse95.altervista.org/chip.htm
```

Anche se è di una **Innofire CHIP** (scheda Micronova, non LX64), è la
**fotografia esatta di come sono fatti questi parametri**: nome, valore di
default, cosa fa, unità, e in quali casi alzare o abbassare.

Estratto (i nomi tornano utili per riconoscere i menu della Calgary):

| Param | Significato | Default |
|---|---|---|
| `A1 A2 A3` | giri/s estrattore fumi in P1-P2-P3 | 25 / 28 / 32 |
| `AA` `Ar` `AH` | giri fumi in 1ª accensione / 2ª / warmup | 28 / 32 / 32 |
| `P1 P2 P3` | % pellet per potenza | 20 / 26 / 34 |
| `PA` `Pr` `PH` | % pellet in accensione / 2ª fase / riscaldamento | 15 / 20 / 20 |
| `tp` | tempo precarico | 8 (×10 s) |
| `ds` | delta start (ΔT fumi per passare Ac→Ar) | 15 °C |
| `tA` | temperatura fumi per passare in potenza | 9 (×10 °C) |
| `tS` | sotto questa T fumi → Stop Fiamma | 80 °C |
| `tF` | sopra questa → blocco H7 | 32 (×10 °C) |
| `AJ` | taratura termocoppia | 10 °C |
| `At` | autoregolazione ON/OFF | on |
| `L1-L3` / `H1-H3` | % pellet min/max per potenza | |
| `t1-t3` | temperature obiettivo per potenza | |
| `tH` | durata warmup | 5 min |
| `gb` | gestione black-out | dg |
| `Acc`, `H P1..H P3` | nº accensioni, ore di lavoro | |

Anche qui c'è la **procedura di accesso** (per quella serie):

> tenere premuto **SET** → compare `tS` → premere `+` fino a `PA 0` → `SET`
> → si entra nei parametri. Con `PA13` si entra nel **collaudo a freddo**
> (attiva un componente alla volta: resistenza, motore fumi, coclea, …).

Sulla Calgary il display è un pannello sinottico diverso, ma la logica
(SET prolungato → tS → PA…) è la stessa famiglia: vale la pena provarla.

---

## 4. Altri

- **BricoZone (BE)** — "Réglages poêle à pellets edilkamin – base de
  connaissances", 15 pagine di regolazioni condivise:
  `https://www.bricozone.be/t/reglages-poele-a-pellets-granules-edilkamin-base-de-connaissances.56430`
- **briseoceane.fr** — pagina dedicata al codice del menu tecnico Edilkamin.
- **Gruppo Facebook** "Poêle à Pellet astuces et dépannages" — conferma che il
  kit WiFi LX (cod. 1009270) è compatibile **solo con schede LX32 e LX64**.

---

## Cosa fare, in ordine

1. ~~**Prova `C7`**~~ → fatto: sulla Calgary è **`-13`**.
2. **Dentro il menu `-13` cerca una voce `Modbus` / `485` / `seriale` /
   `indirizzo` / `baud`**: è la cosa che vale più di tutte le altre.
   Se c'è, la strada dei dati è aperta.
3. **Annota tutti i menu**: i 3 fogli del tecnico sono la mappa dei parametri,
   ma serve sapere in quale schermata appare ognuno.
4. **Ponticella i pin 5-6** del DB9 a caldaia in stand-by: se parte dopo ~15 s,
   hai la conferma del contatto.
5. **Registrati su stufapellet** e leggi "Accensione da remoto via RS-232":
   è l'unica discussione che parla del nostro caso specifico.
6. **Non modificare i parametri** finché non hai un backup (foto di ogni
   schermata, valore per valore). Guardare sì, scrivere no.
