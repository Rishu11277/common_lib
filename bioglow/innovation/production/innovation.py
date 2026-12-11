"""Smart Drain firmware. Build with run-innovation.swift."""
from typing import Final

from arduino import (
    A3,
    A4,
    HIGH,
    LOW,
    NAN,
    OUTPUT,
    FloatArray,
    Sample,
    Serial,
    ULong,
    analogRead,
    analogReadResolution,
    digitalWrite,
    init_sensors,
    isnan,
    millis,
    pinMode,
    read_tds,
    read_temperature,
    set_tds_temperature,
)

# Wiring and ADC settings

TEMP_PIN: Final[int] = 2
TURBIDITY_PIN: Final[int] = A3
TDS_PIN: Final[int] = A4
DIRTY_MOTOR_PIN: Final[int] = 9
CLEAN_MOTOR_PIN: Final[int] = 10

ADC_BITS: Final[int] = 14
VREF: Final[float] = 5.0
ADC_MAX: Final[float] = (1 << ADC_BITS) - 1

# Trimmed mean: 8,192 samples in 128 blocks of 64.
GROUPS: Final[int] = 128
GROUP_SIZE: Final[int] = 64
TRIM: Final[int] = 12

# Routing thresholds and sampling interval
DISABLED_TURBIDITY_NTU: Final[float] = 5.0
TURBIDITY_LIMIT: Final[float] = 10.0
TDS_LIMIT: Final[float] = 500.0
HYSTERESIS: Final[float] = 0.9

READ_INTERVAL_MS: Final[ULong] = 1000

# Sensor calibration and valid temperature range
TURBIDITY_OFFSET: Final[float] = 0.0
NTU_A: Final[float] = -1120.4
NTU_B: Final[float] = 5742.3
NTU_C: Final[float] = -4352.9
NTU_MIN_VOLTAGE: Final[float] = 2.5
NTU_MAX: Final[float] = 3000.0
TEMP_MIN: Final[float] = -5.0
TEMP_MAX: Final[float] = 80.0

# Status codes used to select the route and serial label.
GOOD: Final[int] = 0
BAD: Final[int] = 1
UNKNOWN: Final[int] = 2
UNKNOWN_GOOD: Final[int] = 3
UNKNOWN_BAD: Final[int] = 4

# Sensor history and serial mode selection
use_measured_turbidity: bool = True
turbidity_bad: bool = False
tds_bad: bool = False
turbidity_seen: bool = False
tds_seen: bool = False
last_read: ULong = 0


def read_turbidity_sample() -> float:
    return analogRead(TURBIDITY_PIN) * VREF / ADC_MAX


def trimmed_block_mean(read_sample: Sample) -> float:
    groups: FloatArray[GROUPS] = [0.0] * GROUPS
    for block in range(GROUPS):
        total: float = 0.0
        for sample in range(GROUP_SIZE):
            total += read_sample()
        average: float = total / GROUP_SIZE

        # Insert the new average into the sorted prefix.
        index: int = block - 1
        while index >= 0 and groups[index] > average:
            groups[index + 1] = groups[index]
            index -= 1
        groups[index + 1] = average

    # Discard the lowest and highest 12 block means.
    retained_sum: float = 0.0
    for group in range(TRIM, GROUPS - TRIM):
        retained_sum += groups[group]
    return retained_sum / (GROUPS - 2 * TRIM)


def valid_temperature(temperature: float) -> bool:
    return not isnan(temperature) and temperature > TEMP_MIN and temperature < TEMP_MAX


def voltage_to_ntu(voltage: float) -> float:
    if voltage < NTU_MIN_VOLTAGE:
        return NTU_MAX
    zero: float = 0.0
    return max(zero, NTU_A * voltage * voltage + NTU_B * voltage + NTU_C)


def read_tds_ppm(temperature: float) -> float:
    if not valid_temperature(temperature):
        return NAN
    set_tds_temperature(temperature)
    ppm: float = trimmed_block_mean(read_tds)
    return ppm if ppm >= 0 else NAN


def alarm_state(valid: bool, previous: bool, value: float, limit: float) -> bool:
    if not valid:
        return previous
    return value >= limit * (HYSTERESIS if previous else 1.0)


def routing_status(turbidity_valid: bool, tds_valid: bool) -> int:
    if (turbidity_valid and turbidity_bad) or (tds_valid and tds_bad):
        return BAD
    if turbidity_valid and tds_valid:
        return GOOD
    if not turbidity_seen or not tds_seen:
        return UNKNOWN
    if (not turbidity_valid and turbidity_bad) or (not tds_valid and tds_bad):
        return UNKNOWN_BAD
    return UNKNOWN_GOOD


def classify_reading(ntu: float, ppm: float, routing_ntu: float) -> int:
    global turbidity_bad, tds_bad, turbidity_seen, tds_seen
    turbidity_valid: bool = not isnan(ntu)
    tds_valid: bool = not isnan(ppm)
    turbidity_bad = alarm_state(turbidity_valid, turbidity_bad, routing_ntu, TURBIDITY_LIMIT)
    tds_bad = alarm_state(tds_valid, tds_bad, ppm, TDS_LIMIT)
    turbidity_seen = turbidity_seen or turbidity_valid
    tds_seen = tds_seen or tds_valid
    return routing_status(turbidity_valid, tds_valid)


def update_motors(divert: bool) -> None:
    # Deactivate the other route before enabling the selected one.
    digitalWrite(CLEAN_MOTOR_PIN if divert else DIRTY_MOTOR_PIN, LOW)
    digitalWrite(DIRTY_MOTOR_PIN if divert else CLEAN_MOTOR_PIN, HIGH)


def print_motor_commands(divert: bool, include_mode: bool) -> None:
    Serial.print("Dirty: ")
    Serial.print("ON" if divert else "OFF")
    Serial.print(" | Clean: ")
    Serial.print("OFF" if divert else "ON")
    if include_mode:
        Serial.print(" | Mode: T" if use_measured_turbidity else " | Mode: N")
    Serial.println()


def print_value(label: str, value: float, valid: bool) -> None:
    Serial.print(label)
    if valid:
        Serial.print(value)
    else:
        Serial.print("UNKNOWN")


def status_text(status: int) -> str:
    if status == GOOD:
        return "GOOD"
    if status == BAD:
        return "BAD"
    if status == UNKNOWN_GOOD:
        return "UNKNOWN/GOOD"
    if status == UNKNOWN_BAD:
        return "UNKNOWN/BAD"
    return "UNKNOWN"


def print_readings(temperature: float, ppm: float, ntu: float, voltage: float, status: int) -> None:
    # Field order and labels are part of the macOS display protocol.
    print_value("Temp: ", temperature, valid_temperature(temperature))
    print_value(" C | TDS: ", ppm, not isnan(ppm))
    print_value(" ppm | Turbidity: ", ntu, not isnan(ntu))
    Serial.print(" NTU (")
    Serial.print(voltage, 4)
    Serial.print(" V) | ")
    Serial.print(status_text(status))
    Serial.print(" | ")
    print_motor_commands(status == BAD, True)


def read_mode_commands() -> None:
    global use_measured_turbidity, turbidity_bad
    for index in range(16):
        if not Serial.available():
            break
        command: int = Serial.read()
        if command == ord("T") or command == ord("N"):
            active: bool = command == ord("T")
            if active != use_measured_turbidity:
                turbidity_bad = False
            use_measured_turbidity = active


def setup() -> None:
    global last_read
    Serial.begin(115200)
    digitalWrite(DIRTY_MOTOR_PIN, LOW)
    digitalWrite(CLEAN_MOTOR_PIN, LOW)
    pinMode(DIRTY_MOTOR_PIN, OUTPUT)
    pinMode(CLEAN_MOTOR_PIN, OUTPUT)
    update_motors(False)
    Serial.print("Startup motor commands | ")
    print_motor_commands(False, False)

    analogReadResolution(ADC_BITS)
    init_sensors(TEMP_PIN, TDS_PIN, VREF, ADC_MAX + 1)
    last_read = millis()


def loop() -> None:
    global last_read
    read_mode_commands()
    if millis() - last_read < READ_INTERVAL_MS:
        return
    last_read = millis()

    temperature: float = read_temperature()
    voltage: float = trimmed_block_mean(read_turbidity_sample) + TURBIDITY_OFFSET
    ntu: float = voltage_to_ntu(voltage)
    ppm: float = read_tds_ppm(temperature)

    routing_ntu: float = ntu if use_measured_turbidity else DISABLED_TURBIDITY_NTU
    status: int = classify_reading(ntu, ppm, routing_ntu)
    update_motors(status == BAD)
    print_readings(temperature, ppm, routing_ntu, voltage, status)
