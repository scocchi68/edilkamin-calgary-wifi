# Parametri, misure e analisi

Obiettivo: non solo accendere/spegnere, ma **capire cosa sta facendo la caldaia**
e verificare che lavori come deve.

---

## 1. Cosa può darti la scheda LX-64 (via seriale)

Sono i valori che il firmware usa per gestire la combustione. Leggibili dalla
porta seriale (DB9 / SERIALE / RADIO), tipicamente come registri RAM + EEPROM:

| Parametro | A cosa serve nell'analisi |
|---|---|
| temperatura fumi | curva di accensione, regime, spegnimento |
| temperatura acqua (mandata/ritorno) | ΔT impianto, resa |
| set point acqua / ambiente | confronto con il reale |
| potenza impostata (P1–P4) | correlazione con consumi e temperature |
| **giri ventola fumi** | portata d'aria reale (il dato più vicino al "flusso d'aria") |
| **giri/cicli coclea** | consumo pellet stimato |
| stato macchina (off, accensione, lavoro, pulizia, spegnimento, allarme) | sequenza temporale degli eventi |
| codice allarme | diagnosi |
| ore di funzionamento, n° accensioni | usura, statistica |
| temperatura sonda puffer (se presente) | gestione accumulo |

Con questi dati si ricostruisce **tutto il ciclo di combustione**, senza toccare
la caldaia.

### Cosa la scheda NON misura

| Grandezza | Perché manca | Come ottenerla |
|---|---|---|
| O₂, CO, CO₂ | nessun sensore nel canale fumi | analizzatore fumi (tecnico) |
| portata d'aria in m³/h | solo indirettamente (giri ventola) | sensore di pressione differenziale |
| potere calorifico / umidità del pellet | ignoto al firmware | bilancia + datasheet fornitore |
| portata acqua | non misurata | flussometro |

---

## 2. Se la seriale non si apre: strumentazione esterna

Alternativa legittima (e a volte più affidabile) all'accesso al firmware.
Tutti i sensori si leggono con lo stesso ESP32-S3 e finiscono in Home Assistant
insieme ai comandi.

| Sensore | Misura | Costo indic. | Note |
|---|---|---|---|
| MAX31855 / MAX6675 + termocoppia K | temperatura fumi | 10–20 € | sonda da inserire nel canale fumi, **fuori** dalla camera |
| MPXV7002DP (o SDP810) | ΔP camera combustione → portata aria | 15–40 € | il dato che ti interessa davvero per la combustione |
| SCT-013 + ADS1115 | corrente ventola fumi → RPM stimati | 15 € | non invasivo, morsetto sul cavo |
| HX711 + cella di carico | peso pellet residuo → consumo reale | 10–20 € | la misura più onesta dei consumi |
| flussometro a turbina | portata acqua | 20–30 € | per il rendimento |
| DS18B20 | temperatura mandata/ritorno | 5 € | se non leggibile da scheda |

---

## 3. I numeri che dicono se "fa quello che deve"

### Rendimento stimato

```
Q_utile [kW] ≈ 0,0698 × portata_acqua [l/min] × ΔT [°C]
Q_combustibile [kW] = consumo_pellet [kg/h] × 4,8
η ≈ Q_utile / Q_combustibile
```

Senza flussometro si può usare la portata nominale della pompa, accettando
l'errore. Con il solo ΔT si vede già **se la caldaia modula**.

### Altri indicatori utili

| KPI | Come leggerlo | Cosa indica |
|---|---|---|
| **ΔT fumi−acqua** | differenza istantanea | scambio termico: se cresce, scambiatori sporchi |
| **pendenza fumi in accensione** | °C/min nei primi 10 min | qualità dell'accensione |
| **tempo al set point** | minuti da start a T_target | potenza reale vs nominale |
| **stabilità in regime** | deviazione std di T_fumi a potenza fissa | combustione regolare o irregolare |
| **cicli on/off al giorno** | conteggio transizioni | sovradimensionamento / isteresi |
| **consumo per °C guadagnato** | kg/h ÷ ΔT | efficienza complessiva |
| **allarmi per mese** | conteggio | affidabilità |

### Calibrazione del consumo (senza HX711)

1. pesa una quantità nota di pellet (es. 10 kg)
2. fai funzionare la caldaia a potenza fissa per 2 ore
3. pesa il residuo → kg/h per quella potenza
4. ripeti per P1–P4 e costruisci la tabella

È il modo più semplice per avere numeri veri senza sensori aggiuntivi.

---

## 4. Analisi fumi professionale

CO, CO₂, O₂, tiraggio e rendimento di combustione **non si ricavano dai dati
della scheda**: servono un analizzatore fumi e un tecnico abilitato. In Italia è
previsto il controllo periodico dell'impianto (UNI 10683 / 10389) — quella è la
misura "vera", da fare una volta all'anno, non in continuo.

L'analisi dei dati della scheda serve a **capire il comportamento tra un
controllo e l'altro** e a individuare derive prima che diventino un problema.

---

## 5. Stack software

```
ESP32-S3  --ESPHome-->  Home Assistant  -->  InfluxDB  -->  Grafana
                              |
                        notifiche / automazioni
```

- **ESPHome**: lettura seriale + sensori esterni + relè TA
- **Home Assistant**: dashboard e automazioni
- **InfluxDB + Grafana**: serie storiche, grafici sovrapposti (fumi vs potenza
  vs consumo), confronto tra cicli

Con 2–3 settimane di storico si vede subito se la caldaia sta cambiando
comportamento (sporco, pellet diverso, ventola che cala).
