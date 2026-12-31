"""Road-safety rules evaluated from AI detections.

Every alert is a suspected event for human review, never proof of
an offence and never an automatic challan.
"""


def evaluate_detections(summary):
    """Return safety alerts for one analyzed image summary."""
    alerts = []
    if summary.get("animals", 0) > 0:
        alerts.append(
            {
                "event_type": "ANIMAL_ON_ROAD",
                "module": "animal_detection",
                "severity": "critical",
                "title": "Animal detected on road (AI, suspected)",
                "description": (
                    "YOLO detected an animal in the uploaded image. "
                    "VMS advice: CAUTION: CATTLE ON ROAD AHEAD. "
                    "Human verification is required."
                ),
            }
        )
    if summary.get("motorcycles", 0) > 0 and summary.get("persons", 0) >= 3:
        alerts.append(
            {
                "event_type": "TRIPLE_RIDING_SUSPECTED",
                "module": "two_wheeler_compliance",
                "severity": "warning",
                "title": "Suspected triple riding (AI)",
                "description": (
                    "A motorcycle and three or more persons were detected "
                    "in one image. This is a suspected event only; a human "
                    "must verify riders before any action."
                ),
            }
        )
    if summary.get("vehicles", 0) >= 8:
        alerts.append(
            {
                "event_type": "HIGH_TRAFFIC_DENSITY",
                "module": "traffic_analytics",
                "severity": "warning",
                "title": "High traffic density in image (AI)",
                "description": (
                    "Eight or more vehicles were detected in one image. "
                    "This is a density indicator, not a congestion proof."
                ),
            }
        )
    return alerts
