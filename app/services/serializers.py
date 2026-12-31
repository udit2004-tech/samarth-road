"""Safe JSON serializers. Never expose password hashes or secrets."""


def user_to_dict(user) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role": user.role.name,
        "role_display_name": user.role.display_name,
        "permissions": sorted(
            permission.code for permission in user.role.permissions
        ),
        "is_active": user.is_active,
        "last_login_at": (
            user.last_login_at.isoformat() if user.last_login_at else None
        ),
    }

def vehicle_to_dict(vehicle) -> dict:
    return {
        "id": vehicle.id,
        "registration_number": vehicle.registration_number,
        "category": vehicle.category,
        "make": vehicle.make,
        "model": vehicle.model,
        "colour": vehicle.colour,
        "fuel_type": vehicle.fuel_type,
        "insurance_status": vehicle.insurance_status,
        "insurance_expiry": (
            vehicle.insurance_expiry.isoformat()
            if vehicle.insurance_expiry
            else None
        ),
        "puc_status": vehicle.puc_status,
        "puc_expiry": (
            vehicle.puc_expiry.isoformat() if vehicle.puc_expiry else None
        ),
        "data_source": vehicle.data_source,
        "created_at": vehicle.created_at.isoformat(),
    }


def event_to_dict(event) -> dict:
    return {
        "id": event.id,
        "event_type": event.event_type,
        "module": event.module,
        "severity": event.severity,
        "status": event.status,
        "title": event.title,
        "description": event.description,
        "source_type": event.source_type,
        "confidence": event.confidence,
        "location_name": event.location_name,
        "latitude": event.latitude,
        "longitude": event.longitude,
        "vehicle_id": event.vehicle_id,
        "device_id": event.device_id,
        "review_status": event.review_status,
        "reviewed_by_id": event.reviewed_by_id,
        "metadata": event.event_metadata,
        "occurred_at": event.occurred_at.isoformat(),
        "created_at": event.created_at.isoformat(),
    }


def device_to_dict(device) -> dict:
    return {
        "id": device.id,
        "device_code": device.device_code,
        "name": device.name,
        "device_type": device.device_type,
        "status": device.status,
        "location_name": device.location_name,
        "latitude": device.latitude,
        "longitude": device.longitude,
        "firmware_version": device.firmware_version,
        "last_seen_at": (
            device.last_seen_at.isoformat() if device.last_seen_at else None
        ),
        "config": device.config,
        "created_at": device.created_at.isoformat(),
    }
