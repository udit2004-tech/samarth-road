"""AI image analysis APIs."""

import hashlib
import uuid
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_from_directory
from flask_login import current_user
from werkzeug.utils import secure_filename

from app.ai_engine.detector import analyze_image
from app.extensions import db
from app.models import Event, Evidence
from app.models.base import utc_now
from app.security.permissions import permission_required
from app.services.audit import record_audit
from app.services.realtime_events import publish_event

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


def evidence_dir():
    path = Path(current_app.instance_path) / "evidence"
    path.mkdir(parents=True, exist_ok=True)
    return path


@ai_bp.post("/analyze")
@permission_required("events.manage")
def analyze():
    """Analyze one uploaded road image with the YOLO detector."""
    uploaded = request.files.get("image")
    if uploaded is None or not uploaded.filename:
        return jsonify({"error": "Please choose an image file."}), 400
    extension = uploaded.filename.rsplit(".", 1)[-1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({"error": "Only JPG, PNG or WEBP images are allowed."}), 400

    file_id = uuid.uuid4().hex
    original_name = f"{file_id}.{extension}"
    annotated_name = f"{file_id}-annotated.jpg"
    original_path = evidence_dir() / original_name
    annotated_path = evidence_dir() / annotated_name
    uploaded.save(original_path)

    try:
        analysis = analyze_image(original_path, annotated_path)
    except Exception:
        return jsonify({"error": "AI analysis failed on this image."}), 500

    summary = analysis["summary"]
    severity = "critical" if summary["animals"] else "info"
    title = (
        f"AI image analysis: {summary['vehicles']} vehicle(s), "
        f"{summary['persons']} person(s), {summary['animals']} animal(s)"
    )
    event = Event(
        event_type="AI_IMAGE_ANALYSIS",
        module="ai_detection",
        severity=severity,
        status="open",
        title=title,
        description=(
            "Real YOLO detection on an uploaded image. "
            "Human review is required before any action."
        ),
        source_type="real",
        confidence=max(
            [d["confidence"] for d in analysis["detections"]], default=None
        ),
        location_name="Uploaded image",
        review_status="pending",
        event_metadata={
            "input_type": "uploaded_image",
            "model_version": analysis["model_version"],
            "summary": summary,
            "detections": analysis["detections"],
            "original_filename": secure_filename(uploaded.filename),
        },
        occurred_at=utc_now(),
    )
    publish_event(event)

    digest = hashlib.sha256(original_path.read_bytes()).hexdigest()
    db.session.add(
        Evidence(
            event_id=event.id,
            file_path=str(annotated_path),
            media_type="image",
            mime_type="image/jpeg",
            sha256=digest,
            captured_at=utc_now(),
        )
    )
    record_audit(
        "ai.image_analyzed",
        user=current_user,
        entity_type="event",
        entity_id=event.id,
        details={"summary": summary, "model": analysis["model_version"]},
    )
    db.session.commit()

    return jsonify(
        {
            "event_id": event.id,
            "title": title,
            "summary": summary,
            "detections": analysis["detections"],
            "model_version": analysis["model_version"],
            "annotated_url": f"/api/ai/evidence/{annotated_name}",
        }
    )


@ai_bp.get("/evidence/<path:filename>")
@permission_required("events.view")
def evidence_file(filename):
    """Serve an annotated evidence image to authorized users only."""
    return send_from_directory(evidence_dir(), secure_filename(filename))
