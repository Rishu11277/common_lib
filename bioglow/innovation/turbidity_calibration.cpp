#include <Arduino.h>

const int TURBIDITY_PIN = A0;
const int ADC_BITS = 14;
const float VREF = 5.0;
const float ADC_MAX = 16383.0;

void setup() {
  Serial.begin(115200);
  analogReadResolution(ADC_BITS);
  pinMode(TURBIDITY_PIN, INPUT);
}

void loop() {
  float voltage = analogRead(TURBIDITY_PIN) * VREF / ADC_MAX;
  Serial.print(voltage, 4);
  Serial.println(" V");
  delay(1000);
}
