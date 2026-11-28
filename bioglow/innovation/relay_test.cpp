#include <Arduino.h>

const int RELAY1_PIN = 9;
const int RELAY2_PIN = 10;
const unsigned long STEP_DELAY_MS = 1000;

void setup() {
  Serial.begin(115200);

  digitalWrite(RELAY1_PIN, LOW);
  digitalWrite(RELAY2_PIN, LOW);
  pinMode(RELAY1_PIN, OUTPUT);
  pinMode(RELAY2_PIN, OUTPUT);
}

void loop() {
  digitalWrite(RELAY1_PIN, HIGH);
  Serial.println("| 9 | ON |");
  delay(STEP_DELAY_MS);

  digitalWrite(RELAY2_PIN, HIGH);
  Serial.println("| 10 | ON |");
  delay(STEP_DELAY_MS);

  digitalWrite(RELAY1_PIN, LOW);
  Serial.println("| 9 | OFF |");
  delay(STEP_DELAY_MS);

  digitalWrite(RELAY2_PIN, LOW);
  Serial.println("| 10 | OFF |");
  delay(STEP_DELAY_MS);
}
