"""Real-time Socket.IO handlers."""

from flask_login import current_user
from flask_socketio import emit


def register_realtime(socketio):
    """Register authenticated Socket.IO handlers."""

    @socketio.on("connect")
    def handle_connect():
        if not current_user.is_authenticated:
            return False
        emit(
            "connection_status",
            {
                "status": "connected",
                "user": current_user.full_name,
                "role": current_user.role.name if current_user.role else None,
            },
        )
        return True

    @socketio.on("ping_server")
    def handle_ping():
        if not current_user.is_authenticated:
            return False
        emit("pong_server", {"status": "ok"})
        return True
