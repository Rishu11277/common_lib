#include <Arduino.h>
#include <algorithm>

// Standalone calibration wiring; the live firmware uses A3.
constexpr int TURBIDITY_PIN = A0;
const int ADC_BITS = 14;
const float VREF = 5.0;
constexpr float ADC_MAX = (1UL << ADC_BITS) - 1;

const int SAMPLE_COUNT = 8192;
const int TRIM_COUNT = SAMPLE_COUNT / 10;
static uint16_t readings[SAMPLE_COUNT];

void setup() {
  Serial.begin(115200);
  analogReadResolution(ADC_BITS);
  pinMode(TURBIDITY_PIN, INPUT);
}

// Calibration trims individual samples, not the live firmware's block averages.
float readCalibrationVoltage() {
  for (int i = 0; i < SAMPLE_COUNT; i++) {
    readings[i] = analogRead(TURBIDITY_PIN);
  }

  std::sort(readings, readings + SAMPLE_COUNT);

  uint32_t sum = 0;
  for (int i = TRIM_COUNT; i < SAMPLE_COUNT - TRIM_COUNT; i++) {
    sum += readings[i];
  }

  const float average = static_cast<float>(sum) / (SAMPLE_COUNT - 2 * TRIM_COUNT);
  return average * VREF / ADC_MAX;
}

void loop() {
  Serial.print(readCalibrationVoltage(), 4);
  Serial.println(" V");
  delay(1000);
}
