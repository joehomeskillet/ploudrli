"""Group capability shared by the versioned API."""

from src.auth.permissions import CREATE_GROUPS, user_can


def can_create_groups(user) -> bool:
    """Whether the user may create a group now (#576)."""
    return user_can(user, CREATE_GROUPS)
