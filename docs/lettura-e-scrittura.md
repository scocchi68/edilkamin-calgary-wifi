# Leggere e scrivere sulla scheda

Sì: la memoria della LX-64 non è solo leggibile, è **leggibile e scrivibile**.
È il motivo per cui questa strada è migliore del semplice IR.

Ma "si può" non significa "si può fare alla leggera". Tre regole, poi la procedura.

---

## 0. Le tre regole

### 1. Backup completo prima di scrivere qualsiasi cosa

Prima di inviare il primo comando di scrittura, fai un **dump completo** di RAM e
EEPROM e salvalo su file, con data e versione firmware.

Serve a tre cose:
- se qualcosa va storto, hai da dove ripristinare
- se scrivi un valore sbagliato, sai com'era prima
- diventa il tuo "snapshot di riferimento" per capire cosa cambia

### 2. Comandi in RAM, impostazioni in EEPROM

| | RAM | EEPROM |
|---|---|---|
| volatilità | si azzera allo spegnimento (ma spesso tamponata a batteria) | permanente |
| cicli di scrittura | illimitati in pratica | 10.000–100.000 |
| uso corretto | **comandi**: on/off, set point temporaneo, tasti | **configurazione**: parametri, timer, ora |

Scrivere in EEPROM ogni 10 secondi la consuma. Scrivi in EEPROM solo quando
cambi davvero un'impostazione.

### 3. Un parametro alla volta, e verifica sempre

Dopo ogni scrittura, **rileggi** l'indirizzo. Se il valore non è cambiato, la
scrittura è stata ignorata (indirizzo protetto, funzione sbagliata, checksum).

---

## 1. Mappare gli indirizzi in modo sicuro

Il modo classico, senza rischi e senza indovinare:

1. **Snapshot A** — dump completo di RAM + EEPROM
2. cambia **una sola impostazione dal display** della caldaia
   (es. set point da 22 a 24 °C)
3. **Snapshot B** — nuovo dump completo
4. fai il **diff** tra A e B: l'indirizzo che è cambiato è quello del set point
5. annotalo, poi ripeti con la potenza, la temperatura, un timer, ecc.

Così ogni indirizzo è **verificato sperimentalmente**, non dedotto.

Script di supporto: `tools/decode_rwms.py` per leggere i log, e un semplice
`diff` tra due dump per trovare le differenze.

---

## 2. Cosa si può comandare in sicurezza

| Cosa | Rischio | Note |
|---|---|---|
| accensione / spegnimento | basso | usa il registro comandi, non forzare gli stati intermedi |
| set point temperatura | basso | verifica che il firmware lo accetti |
| livello potenza P1–P4 | basso | |
| comandi tipo telecomando (P+, P−, T+, T−) | **molto basso** | è il modo più sicuro: fai quello che farebbe il telecomando |
| timer / ora | basso | solo se ti servono |
| lettura di tutto | nullo | |

Il **registro dei comandi** (quello che il firmware usa per il telecomando) è la
scelta migliore: scrivi "premi P+" e la caldaia esegue la sua logica normale,
con tutte le protezioni attive.

---

## 3. Cosa NON toccare

Questi parametri governano la combustione o la sicurezza. Si cambiano **solo dal
menu service**, con cognizione, e mai da remoto:

- dosaggio coclea, tempi di carico pellet
- curve e velocità della ventola fumi
- soglie di temperatura fumi (allarme sovratemperatura)
- tempi delle fasi di accensione e spegnimento
- configurazione sonde (tipo NTC, offset)
- soglie di intervento pressostato / termostato

Modificarli può portare a **combustione incompleta, CO, ritorno di fiamma,
surriscaldamento**, e rende l'apparecchio non conforme alle emissioni dichiarate.
In caso di sinistro, l'assicurazione può contestare la modifica.

Regola pratica: **se non sai esattamente cosa fa quel byte, non scriverlo.**

---

## 4. Ripristino

Se dopo una scrittura la caldaia si comporta in modo strano:

1. non insistere con altri comandi
2. togli alimentazione, riavvia
3. se il problema resta, riscrivi l'EEPROM dallo snapshot iniziale
4. se non basta, il menu service ha quasi sempre "ripristino parametri di
   fabbrica" — usalo prima di pensare alla scheda nuova

Tieni una copia del dump **fuori** dal PC (cloud o chiavetta): è l'unica cosa che
ti salva se il disco muore.

---

## 5. Aspettativa realistica

Il lavoro vero non è scrivere i byte: è **capire quali byte**. Con la procedura
snapshot/diff servono 2–3 serate per mappare le 10–15 voci che ti interessano.
Il resto della memoria non ti serve e non va toccato.
