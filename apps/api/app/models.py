"""Import all SQLAlchemy models so metadata is complete for Alembic."""

from app.modules.api_keys.models import ApiKey  # noqa: F401
from app.modules.auth.models import EmailToken, User, UserSession  # noqa: F401
from app.modules.devices.models import Device, DeviceToken, PairingCode  # noqa: F401
from app.modules.messages.models import Message  # noqa: F401
from app.modules.plugins.models import Plugin, PluginFile, PluginRecord  # noqa: F401
from app.modules.workspaces.models import Membership, Workspace  # noqa: F401
