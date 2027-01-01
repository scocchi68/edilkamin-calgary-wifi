/*
 * =====================================================================
 *  Edilkamin Calgary / scheda LINX LX-64-AIR
 *  Sniffer + probe UART (connettore RADIO, header SERIALE o DB9 RS-232)
 * =====================================================================
 *
 *  Cosa fa
 *  -------
 *  1) Ascolta la linea seriale e stampa i frame in esadecimale, separati
 *     dalle pause (> 15 ms).
 *  2) Con ACTIVE_PROBE = 1 invia anche una lettura (RAM 0x21 = stato stufa)
 *     ogni 3 secondi e verifica se la risposta rispetta il protocollo Rwms:
 *         LOCATION = (CHECKSUM - DATA) & 0xFF
 *
 *  Se la risposta a "00 21" e' di 2 byte e (b0 - b1) == 0x00  ->  e' Rwms.
 *
 *  Cablaggio (VEDERE README, sezione sicurezza)
 *  --------------------------------------------
 *  A) linea TTL 5V (connettore RADIO / header SERIALE)
 *       Stufa TX  ---[ 10k / 20k partitore ]--->  GPIO_RX  (4)
 *       Stufa RX  <--[ 1k serie, open-drain ]---  GPIO_TX  (5)
 *       GND stufa ------------------------------>  GND
 *
 *  B) porta DB9 RS-232 (quella del modulo ufficiale LX-WIFI-01)
 *       DB9 pin 3 (TXD stufa) -> MAX3232 -> GPIO_RX (4)
 *       DB9 pin 2 (RXD stufa) <- MAX3232 <- GPIO_TX (5)
 *       DB9 pin 5 (GND)       ----------------------> GND
 *
 *  ATTENZIONE: l'RS-232 lavora a +/-12 V. Collegarlo diretto a un GPIO
 *  dell'ESP32 lo brucia. Il MAX3232 non e' opzionale.
 *
 *  NON collegare MAI il pin a ~20 V del connettore modulo.
 *  In caso di dubbio usa il circuito con optoaccoppiatori (vedi README).
 *
 *  Output seriale USB: 115200 baud
 * =====================================================================
 */

#include <Arduino.h>

// ------------------------- configurazione ---------------------------
#define PIN_RX        4        // ESP32 RX  <- stufa TX
#define PIN_TX        5        // ESP32 TX  -> stufa RX
#define BAUD          1200     // prova 1200, poi 9600 8N1, 19200 8E1
#define GAP_US        15000UL  // pausa che separa due frame
#define ACTIVE_PROBE  1        // 1 = invia anche le letture, 0 = solo ascolto
#define PROBE_MS      3000     // intervallo tra due letture
// --------------------------------------------------------------------

HardwareSerial Stove(1);

uint8_t  frame[64];
uint8_t  frameLen   = 0;
uint32_t lastByteUs = 0;
uint32_t lastProbe  = 0;

void printHex(const uint8_t *b, uint8_t n) {
  for (uint8_t i = 0; i < n; i++) {
    Serial.printf("%02X ", b[i]);
  }
}

// Interpreta 2 byte come risposta Rwms a una lettura
void tryDecodeRwms(const uint8_t *b, uint8_t n) {
  if (n != 2) return;

  uint8_t checksum = b[0];
  uint8_t data     = b[1];
  uint8_t location = (uint8_t)(checksum - data);

  if (location == 0x00) {
    Serial.printf("   -> RWMS OK  RAM   0x%02X = 0x%02X (%u)\n",
                  data, data, data);
  } else if (location == 0x20) {
    Serial.printf("   -> RWMS OK  EEPROM 0x%02X = 0x%02X (%u)\n",
                  data, data, data);
  } else {
    Serial.printf("   -> checksum non Rwms (loc calcolata 0x%02X)\n", location);
  }
}

void flushFrame() {
  if (frameLen == 0) return;

  Serial.printf("[%8lu] %uB : ", (unsigned long)millis(), frameLen);
  printHex(frame, frameLen);
  Serial.println();

  tryDecodeRwms(frame, frameLen);
  frameLen = 0;
}

void probe() {
  // lettura RAM 0x21 = stato stufa
  const uint8_t req[2] = { 0x00, 0x21 };

  Serial.printf("[%8lu] TX  : ", (unsigned long)millis());
  printHex(req, sizeof(req));
  Serial.println("  (read RAM 0x21)");

  flushFrame();                 // chiude eventuale frame in corso
  Stove.write(req, sizeof(req));
  Stove.flush();
}

void setup() {
  Serial.begin(115200);
  delay(1500);

  Serial.println();
  Serial.println("==============================================");
  Serial.println(" Edilkamin / LINX LX-64 - sniffer porta seriale");
  Serial.printf (" %d baud, 8N2, RX=GPIO%d TX=GPIO%d\n", BAUD, PIN_RX, PIN_TX);
  Serial.printf (" probe attivo: %s\n", ACTIVE_PROBE ? "SI" : "no");
  Serial.println("==============================================");

  Stove.begin(BAUD, SERIAL_8N2, PIN_RX, PIN_TX);
  Stove.setTimeout(50);

#if ACTIVE_PROBE
  // TX in open-drain: la linea e' tirata alta dal lato stufa.
  // Se usi un level shifter push-pull, commenta la riga seguente.
  pinMode(PIN_TX, OUTPUT_OPEN_DRAIN);
  digitalWrite(PIN_TX, HIGH);
#endif

  lastByteUs = micros();
  lastProbe  = millis();
}

void loop() {
  while (Stove.available()) {
    uint8_t b = (uint8_t)Stove.read();

    if (frameLen < sizeof(frame)) {
      frame[frameLen++] = b;
    }
    lastByteUs = micros();
  }

  // chiusura frame per timeout
  if (frameLen > 0 && (micros() - lastByteUs) > GAP_US) {
    flushFrame();
  }

#if ACTIVE_PROBE
  if (millis() - lastProbe > PROBE_MS) {
    lastProbe = millis();
    probe();
  }
#endif
}
