# SAMARTH-Road

Smart Automated Monitoring & Road Traffic Hub
Intelligent Roads. Safer Journeys. Smarter India.

An AI, computer-vision and IoT based smart traffic monitoring and road
safety prototype for Indian urban and rural roads.

## Status

Phase 2 project setup in progress. The ten core modules are built and
tested phase by phase; unfinished features are never presented as complete.

## Core modules

1. ANPR and FASTag/toll monitoring
2. Two-wheeler safety and compliance
3. Side-lane and diversion monitoring
4. Urban and rural overloading detection
5. Fake or tampered number plate anomaly detection
6. Emergency vehicle detection and simulated green corridor
7. Night high-beam and glare detection
8. Animal detection on highways
9. Waterlogging and rural blind-spot monitoring
10. Hit-and-run suspect alerting

## Technology

- Python 3.12, Flask, Flask-SocketIO, SQLAlchemy, SQLite
- OpenCV, Ultralytics YOLO, EasyOCR (AI phase)
- Arduino Uno and ESP32 (IoT phase, miniature demonstration only)
- HTML, CSS, JavaScript, Bootstrap 5, Chart.js, Leaflet

## Important notes

- VAHAN, e-Challan, FASTag and payment integrations are mock/sandbox
  adapters until authorized access is obtained.
- A detection is a suspected event for human review, not proof of a
  legal offence.
- This prototype never controls real fuel dispensers, public traffic
  signals, physical bollards in occupied paths, or real vehicles.
- No government approval or affiliation is claimed.

## Local setup

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

Application run instructions are added with the backend phase.


## Progress

Phase 3 backend complete: authentication, RBAC with 9 roles and 22 permissions, core APIs, mock government adapters, sandbox payments and labelled demo data. 15 automated tests pass. Next: Phase 4 premium ICCC dashboard.


## Software prototype status

Working now: secure login and RBAC, ICCC dashboard with charts
and GIS map, real-time live feed, YOLO image analysis, ANPR OCR
with Indian plate correction, AI safety rules, simulated IoT
sensors and actuators with bollard safety interlock, hit-and-run
suspect alerts, citizen grievances, road safety analytics,
notifications, audit logs, Hindi/English sidebar and CSV reports.

Government integrations are mock or sandbox adapters. Hardware
is simulated until the miniature model is built and connected.
Every AI detection is suspected and requires human review.
