"""Mock adapters for restricted government and payment integrations.

These return deterministic demonstration data only. They must be replaced
with authorized APIs before any real-world use, and every response is
labelled as mock or sandbox.
"""

import hashlib
import hmac
import os
import re
import uuid


def normalize_registration(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", value.upper())


def _seed(registration: str) -> int:
    digest = hashlib.sha256(registration.encode()).hexdigest()
    return int(digest[:8], 16)


def vahan_lookup(registration: str) -> dict:
    registration = normalize_registration(registration)
    seed = _seed(registration)
    categories = ["motorcycle", "car", "auto_rickshaw", "truck"]
    colours = ["white", "black", "silver", "blue", "red"]
    return {
        "mode": "mock",
        "source": "mock-vahan-adapter",
        "registration_number": registration,
        "category": categories[seed % len(categories)],
        "colour": colours[seed % len(colours)],
        "fuel_type": "petrol" if seed % 2 else "diesel",
        "insurance_status": "valid" if seed % 3 else "expired",
        "puc_status": "valid" if seed % 4 else "expired",
        "note": "Demonstration data only. Not a government record.",
    }


def echallan_lookup(registration: str) -> dict:
    registration = normalize_registration(registration)
    seed = _seed(registration)
    challans = []
    if seed % 2:
        challans.append(
            {
                "challan_number": f"MOCK-{seed % 100000:05d}",
                "offence": "Helmet not worn (mock)",
                "amount": 1000,
                "status": "pending",
            }
        )
    return {
        "mode": "mock",
        "source": "mock-echallan-adapter",
        "registration_number": registration,
        "challans": challans,
        "note": "Demonstration data only. Not a government record.",
    }


def fastag_lookup(registration: str) -> dict:
    registration = normalize_registration(registration)
    seed = _seed(registration)
    return {
        "mode": "mock",
        "source": "mock-fastag-adapter",
        "registration_number": registration,
        "balance": seed % 500,
        "status": "active" if seed % 5 else "low_balance",
        "note": "Demonstration data only. Not a bank record.",
    }


def create_payment_order(amount: int, purpose: str) -> dict:
    if amount <= 0:
        raise ValueError("amount must be positive")
    order_id = f"sandbox_{uuid.uuid4().hex[:16]}"
    secret = os.getenv("PAYMENT_WEBHOOK_SECRET", "sandbox-secret")
    signature = hmac.new(
        secret.encode(),
        f"{order_id}|{amount}|{purpose}".encode(),
        hashlib.sha256,
    ).hexdigest()
    return {
        "mode": "sandbox",
        "order_id": order_id,
        "amount": amount,
        "currency": "INR",
        "purpose": purpose,
        "signature": signature,
        "note": "Sandbox order only. No real money moves.",
    }


def verify_payment_signature(order_id, amount, purpose, signature) -> bool:
    secret = os.getenv("PAYMENT_WEBHOOK_SECRET", "sandbox-secret")
    expected = hmac.new(
        secret.encode(),
        f"{order_id}|{amount}|{purpose}".encode(),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, str(signature))
