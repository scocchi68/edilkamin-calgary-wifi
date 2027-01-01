/*
 * =====================================================================
 *  Test TX interfaccia RS485 — Edilkamin Calgary
 * =====================================================================
 *
 *  Invia 20 byte ogni 400 ms a 1200 baud: il LED TXD dell'interfaccia
 *  deve lampeggiare in modo ben visibile (~2 volte al secondo).
 *
 *  Se il LED TXD lampeggia  ->  ESP32, pin e transceiver funzionano.
 *  Se non lampeggia        ->  problema tra ESP32 e interfaccia.
 *
 *  NON serve nessun collegamento alla caldaia: questo test verifica
 *  solo il percorso ESP32 -> interfaccia.
 * =====================================================================
 */

#define PIN_TX  17
#define PIN_RX  18

HardwareSerial RS(1);

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println("=== TEST TX RS485 ===");
  Serial.println("20 byte ogni 400 ms a 1200 baud");
  Serial.println("Guarda il LED TXD dell'interfaccia: deve lampeggiare");
  Serial.println();

  RS.begin(1200, SERIAL_8N1, PIN_RX, PIN_TX);
}

void loop() {
  uint8_t buf[20];
  memset(buf, 0xFF, sizeof(buf));   // linea tenuta alta: LED ben visibile

  RS.write(buf, sizeof(buf));
  RS.flush();

  Serial.println("TX 20 byte");
  delay(400);
}
