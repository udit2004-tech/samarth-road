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
