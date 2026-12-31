# SAMARTH-Road API Reference

Base URL for local development: http://127.0.0.1:5000

All protected endpoints require a logged-in session and the listed
permission. POST and PATCH requests from the browser must include the
CSRF token returned by GET /api/auth/csrf in the X-CSRFToken header.

## System

- GET / — service information (temporary until the Phase 4 dashboard)
- GET /api/health — database and integration-mode health check

## Authentication

- GET /api/auth/csrf — CSRF token for browser requests
- POST /api/auth/login — email, password, optional remember
- GET /api/auth/me — current user, role and permissions
- POST /api/auth/logout
- POST /api/auth/change-password — current_password, new_password

## Core

- GET /api/dashboard/summary — dashboard.view
- GET /api/vehicles?search=&category=&page=&per_page= — vehicles.view
- POST /api/vehicles — vehicles.manage
- GET /api/vehicles/<id> — vehicles.view
- GET /api/events?module=&severity=&status=&review_status= — events.view
- POST /api/events — events.manage
- PATCH /api/events/<id>/review — events.review
- GET /api/devices?status= — devices.view
- POST /api/devices — devices.manage
- PATCH /api/devices/<id>/heartbeat — devices.manage

## Mock integrations

These are demonstration adapters only. They are not connected to any
government or bank system and must be replaced with authorized APIs
before real-world use.

- GET /api/integrations/vahan/<registration> — vehicles.view, mock
- GET /api/integrations/echallan/<registration> — challans.view, mock
- GET /api/integrations/fastag/<registration> — challans.view, mock
- POST /api/integrations/payments/orders — challans.view, sandbox
- POST /api/integrations/payments/verify — challans.view, sandbox

## Data honesty rules

- Every event carries source_type: real, simulated or planned.
- Demo records are labelled demo/simulated and are never presented as
  real operational data.
- A detection is a suspected event for human review, not proof of a
  legal offence.
