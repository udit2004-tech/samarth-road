"""Integration APIs backed by mock/sandbox adapters until authorized."""

from flask import Blueprint, jsonify, request

from app.integrations.mock_services import (
    create_payment_order,
    echallan_lookup,
    fastag_lookup,
    vahan_lookup,
    verify_payment_signature,
)
from app.security.permissions import permission_required

integrations_bp = Blueprint(
    "integrations", __name__, url_prefix="/api/integrations"
)


@integrations_bp.get("/vahan/<registration>")
@permission_required("vehicles.view")
def vahan(registration):
    return jsonify(vahan_lookup(registration))


@integrations_bp.get("/echallan/<registration>")
@permission_required("challans.view")
def echallan(registration):
    return jsonify(echallan_lookup(registration))


@integrations_bp.get("/fastag/<registration>")
@permission_required("challans.view")
def fastag(registration):
    return jsonify(fastag_lookup(registration))


@integrations_bp.post("/payments/orders")
@permission_required("challans.view")
def payment_order():
    data = request.get_json(silent=True) or {}
    try:
        amount = int(data.get("amount", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "amount must be a number"}), 400
    purpose = str(data.get("purpose", "challan_payment"))
    try:
        return jsonify(create_payment_order(amount, purpose)), 201
    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@integrations_bp.post("/payments/verify")
@permission_required("challans.view")
def payment_verify():
    data = request.get_json(silent=True) or {}
    valid = verify_payment_signature(
        data.get("order_id", ""),
        data.get("amount", 0),
        data.get("purpose", "challan_payment"),
        data.get("signature", ""),
    )
    return jsonify({"valid": valid, "mode": "sandbox"})
