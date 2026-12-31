# SAMARTH-Road Hardware Purchase List

Buy only after checking prices. This list is for a miniature
demonstration model only. Never connect it to public signals,
real bollards, fuel dispensers or vehicles.

## Core boards
- Arduino Uno R3 compatible board x1
- ESP32 DevKit x1
- USB cables for both boards

## Actuators and display
- SG90 servo motor x2 (toll barrier and bollard)
- 5V relay module x1 (dummy LED load only)
- 16x2 LCD with I2C backpack x1
- Red, yellow and green LEDs
- Active buzzer x1

## Sensors
- HC-SR04 ultrasonic sensor x3 (water level and blind spot)
- LDR module x1 (night glare estimate)
- FSR sensor x1 (overloading estimate)
- HX711 with load cell x1 (optional, calibrated weight demo)
- Microphone sound sensor module x1 (siren demo)

## Building material
- Breadboard x1
- Jumper wires (male-male and male-female)
- Regulated 5V external supply for servos
- Resistors 220 ohm and 10k ohm
- Foam board or plywood for a 3 ft x 2 ft miniature road
- Toy vehicles, paint and printed road markings

## Safety rules
- Servo power must come from a regulated external 5V supply,
  with common ground to the controller.
- Relay output connects only to a dummy LED load.
- Bollard must never rise while a vehicle is in its path.
- Emergency release and manual override are mandatory.
