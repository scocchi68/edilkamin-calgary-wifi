/*
 * =====================================================================
 *  Edilkamin Calgary - misura del baud rate reale
 * =====================================================================
 *
 *  Non serve sapere nulla del protocollo: misura la durata dell'impulso
 *  piu' corto sulla linea dati. In una UART asincrona il bit piu' corto
 *  che puo' transitare e' esattamente 1 bit, quindi:
 *
 *      baud ~= 1 / impulso_minimo
 *
 *  Esempi:  833 us -> 1200 baud
 *           417 us -> 2400 baud
 *           208 us -> 4800 baud
 *           104 us -> 9600 baud
 *
 *  Collega SOLO il pin RX e il GND, accendi/spegni la stufa dal display
 *  per generare traffico.
 *
 *  ATTENZIONE AI LIVELLI
 *    - connettore RADIO / header SERIALE (TTL 5V):
 *          stufa TX -> partitore 10k/20k -> GPIO 4
 *    - porta DB9 RS-232 (+/-12V):
 *          stufa TX -> MAX3232 -> GPIO 4      (obbligatorio!)
 *      Collegare il DB9 diretto al GPIO brucia l'ESP32.
 *
 *  Output seriale USB: 115200 baud
 * =====================================================================
 */

#include <Arduino.h>

#define PIN_SNIFF 4
#define REPORT_MS 3000

volatile uint32_t g_lastEdgeUs = 0;
volatile uint32_t g_minPulseUs = 0xFFFFFFFFUL;
volatile uint32_t g_edges       = 0;

void IRAM_ATTR onEdge() {
  uint32_t now = micros();
  uint32_t d   = now - g_lastEdgeUs;
  g_lastEdgeUs = now;

  if (d < g_minPulseUs) g_minPulseUs = d;
  g_edges++;
}

void setup() {
  Serial.begin(115200);
  delay(1500);

  pinMode(PIN_SNIFF, INPUT_PULLUP);
  g_lastEdgeUs = micros();
  attachInterrupt(digitalPinToInterrupt(PIN_SNIFF), onEdge, CHANGE);

  Serial.println();
  Serial.println("==============================================");
  Serial.println(" Autobaud - in attesa di traffico sulla linea");
  Serial.println(" Accendi/spegni la stufa per generare dati");
  Serial.println("==============================================");
}

void loop() {
  static uint32_t lastReport = 0;

  if (millis() - lastReport < REPORT_MS) return;
  lastReport = millis();

  noInterrupts();
  uint32_t minPulse = g_minPulseUs;
  uint32_t edges    = g_edges;
  g_minPulseUs = 0xFFFFFFFFUL;
  g_edges      = 0;
  interrupts();

  if (edges == 0) {
    Serial.println("nessun fronte rilevato (linea ferma o non collegata)");
    return;
  }

  if (minPulse == 0xFFFFFFFFUL || minPulse < 20) {
    Serial.printf("fronti: %lu - impulso troppo corto, disturbo?\n",
                  (unsigned long)edges);
    return;
  }

  uint32_t baud = 1000000UL / minPulse;

  Serial.printf("fronti: %5lu | impulso min: %5lu us | baud stimati: %5lu\n",
                (unsigned long)edges,
                (unsigned long)minPulse,
                (unsigned long)baud);

  const uint32_t std_bauds[] = {1200, 2400, 4800, 9600, 19200, 38400};
  for (uint8_t i = 0; i < sizeof(std_bauds) / sizeof(std_bauds[0]); i++) {
    uint32_t bitUs  = 1000000UL / std_bauds[i];
    long     err    = labs((long)minPulse - (long)bitUs);
    if (err * 100 / (long)bitUs <= 15) {
      Serial.printf("   -> probabile %lu baud\n", (unsigned long)std_bauds[i]);
    }
  }
}
