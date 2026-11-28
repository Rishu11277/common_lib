#include <Arduino.h>
#include <algorithm>

const int TURBIDITY_PIN = A0;
const int ADC_BITS = 14;
const float VREF = 5.0;
const float ADC_MAX = 16383.0;

const int SAMPLE_COUNT = 8192;
const int TRIM_COUNT = SAMPLE_COUNT / 10;
static uint16_t readings[SAMPLE_COUNT];

void setup() {
  Serial.begin(115200);
  analogReadResolution(ADC_BITS);
  pinMode(TURBIDITY_PIN, INPUT);
}

void loop() {
  for (int i = 0; i < SAMPLE_COUNT; i++) {
    readings[i] = analogRead(TURBIDITY_PIN);
  }

  std::sort(readings, readings + SAMPLE_COUNT);

  uint32_t sum = 0;
  for (int i = TRIM_COUNT; i < SAMPLE_COUNT - TRIM_COUNT; i++) {
    sum += readings[i];
  }

  float average = (float)sum / (SAMPLE_COUNT - 2 * TRIM_COUNT);
  float voltage = average * VREF / ADC_MAX;

  Serial.print(voltage, 4);
  Serial.println(" V");
  delay(1000);
}
