from app.ai_engine.video import analyze_video
"""AI image analysis APIs."""

import hashlib
import uuid
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_from_directory
from flask_login import current_user
from werkzeug.utils import secure_filename

from app.ai_engine.anpr import read_plate
from app.ai_engine.detector import analyze_image
from app.ai_engine.rules import evaluate_detections
from app.integrations.mock_services import vahan_lookup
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
    except Exception as error:
        print('Video analysis error:', repr(error))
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

    alerts = []
    for alert in evaluate_detections(summary):
        alert_event = Event(
            event_type=alert["event_type"],
            module=alert["module"],
            severity=alert["severity"],
            status="open",
            title=alert["title"],
            description=alert["description"],
            source_type="real",
            confidence=event.confidence,
            location_name="Uploaded image",
            review_status="pending",
            event_metadata={"parent_event_id": event.id, "summary": summary},
            occurred_at=utc_now(),
        )
        publish_event(alert_event)
        alerts.append({"event_id": alert_event.id, "title": alert_event.title, "severity": alert_event.severity})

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
            "alerts": alerts,
        }
    )


@ai_bp.get("/evidence/<path:filename>")
@permission_required("events.view")
def evidence_file(filename):
    """Serve an annotated evidence image to authorized users only."""
    return send_from_directory(evidence_dir(), secure_filename(filename))


@ai_bp.post("/anpr")
@permission_required("events.manage")
def anpr():
    """Read a number plate from an uploaded image with OCR."""
    uploaded = request.files.get("image")
    if uploaded is None or not uploaded.filename:
        return jsonify({"error": "Please choose an image file."}), 400
    extension = uploaded.filename.rsplit(".", 1)[-1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({"error": "Only JPG, PNG or WEBP images are allowed."}), 400

    file_id = uuid.uuid4().hex
    image_path = evidence_dir() / f"{file_id}-plate.{extension}"
    uploaded.save(image_path)

    try:
        result = read_plate(image_path)
    except Exception as error:
        print('Video analysis error:', repr(error))
        return jsonify({"error": "Plate OCR failed on this image."}), 500

    best = result["best"]
    plate = best["plate"] if best else None
    format_valid = bool(best and best["format_valid"])
    mock_vahan = vahan_lookup(plate) if plate and format_valid else None
    title = (
        f"ANPR plate read: {plate}"
        if plate
        else "ANPR: no plate text could be read"
    )
    event = Event(
        event_type="ANPR_PLATE_READ" if plate else "ANPR_PLATE_NOT_READ",
        module="anpr_toll",
        severity="info" if format_valid else "warning",
        status="open",
        title=title,
        description=(
            "Real OCR reading from an uploaded image. "
            "Vehicle details are mock demonstration data only. "
            "Human verification is required."
        ),
        source_type="real",
        confidence=best["confidence"] if best else None,
        location_name="Uploaded image",
        review_status="pending",
        event_metadata={
            "input_type": "uploaded_image",
            "plate": plate,
            "format_valid": format_valid,
            "candidates": result["candidates"],
            "raw_texts": result["raw_texts"],
            "mock_vahan": mock_vahan,
        },
        occurred_at=utc_now(),
    )
    publish_event(event)
    record_audit(
        "ai.anpr_read",
        user=current_user,
        entity_type="event",
        entity_id=event.id,
        details={"plate": plate, "format_valid": format_valid},
    )
    db.session.commit()
    return jsonify(
        {
            "event_id": event.id,
            "plate": plate,
            "format_valid": format_valid,
            "candidates": result["candidates"],
            "raw_texts": result["raw_texts"],
            "mock_vahan": mock_vahan,
        }
    )



@ai_bp.post("/analyze-video")
@permission_required("events.manage")
def analyze_video_route():
    """Analyze sampled frames from an uploaded road video."""
    uploaded = request.files.get("video")
    if uploaded is None or not uploaded.filename:
        return jsonify({"error": "Please choose a video file."}), 400
    extension = uploaded.filename.rsplit(".", 1)[-1].lower()
    if extension not in {"mp4", "webm", "mov", "avi"}:
        return jsonify({"error": "Only MP4, WEBM, MOV or AVI videos are allowed."}), 400
    video_path = evidence_dir() / f"{uuid.uuid4().hex}-video.{extension}"
    uploaded.save(video_path)
    try:
        analysis = analyze_video(str(video_path))
    except Exception as error:
        print('Video analysis error:', repr(error))
        return jsonify({"error": "AI video analysis failed on this video."}), 500
    summary = analysis["summary"]
    title = (
        f"AI video analysis: max {summary['vehicles']} vehicle(s), "
        f"{summary['persons']} person(s), {summary['animals']} animal(s)"
    )
    event = Event(
        event_type="AI_VIDEO_ANALYSIS",
        module="ai_detection",
        severity="critical" if summary["animals"] else "info",
        status="open",
        title=title,
        description=(
            "Real YOLO detection on sampled video frames. "
            "Counts are maximum observed in sampled frames, "
            "not a total vehicle count. Human review is required."
        ),
        source_type="real",
        location_name="Uploaded video",
        review_status="pending",
        event_metadata={
            "input_type": "uploaded_video",
            "model_version": analysis["model_version"],
            "frames_analyzed": analysis["frames_analyzed"],
            "frames": analysis["frames"],
            "summary": summary,
            "original_filename": secure_filename(uploaded.filename),
        },
        occurred_at=utc_now(),
    )
    publish_event(event)
    alerts = []
    for alert in evaluate_detections(summary):
        alert_event = Event(
            event_type=alert["event_type"],
            module=alert["module"],
            severity=alert["severity"],
            status="open",
            title=alert["title"],
            description=alert["description"],
            source_type="real",
            location_name="Uploaded video",
            review_status="pending",
            event_metadata={"parent_event_id": event.id, "summary": summary},
            occurred_at=utc_now(),
        )
        publish_event(alert_event)
        alerts.append({"event_id": alert_event.id, "title": alert_event.title})
    record_audit(
        "ai.video_analyzed", user=current_user,
        entity_type="event", entity_id=event.id,
        details={"summary": summary, "frames": analysis["frames_analyzed"]},
    )
    db.session.commit()
    return jsonify(
        {
            "event_id": event.id,
            "title": title,
            "summary": summary,
            "frames_analyzed": analysis["frames_analyzed"],
            "alerts": alerts,
        }
    )



