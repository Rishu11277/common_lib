#include <Arduino.h>

const int RELAY1_PIN = 9;
const int RELAY2_PIN = 10;
const unsigned long STEP_DELAY_MS = 1000;

void setup() {
  Serial.begin(115200);

  // Start both relay outputs low.
  digitalWrite(RELAY1_PIN, LOW);
  digitalWrite(RELAY2_PIN, LOW);
  pinMode(RELAY1_PIN, OUTPUT);
  pinMode(RELAY2_PIN, OUTPUT);
}

void runStep(int pin, bool enabled) {
  // Set the output, log the new state, and hold it.
  digitalWrite(pin, enabled ? HIGH : LOW);
  Serial.print("| ");
  Serial.print(pin);
  Serial.print(" | ");
  Serial.print(enabled ? "ON" : "OFF");
  Serial.println(" |");
  delay(STEP_DELAY_MS);
}

void loop() {
  // Switch each relay on, then switch each one off.
  runStep(RELAY1_PIN, true);
  runStep(RELAY2_PIN, true);
  runStep(RELAY1_PIN, false);
  runStep(RELAY2_PIN, false);
}
