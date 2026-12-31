"""Shared Flask extensions, initialised by the application factory."""

from flask_login import LoginManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_migrate import Migrate
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()
socketio = SocketIO(async_mode="threading")
limiter = Limiter(key_func=get_remote_address, default_limits=["600 per hour"])

login_manager.session_protection = "strong"
