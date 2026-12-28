"""Telegram bot name and description models.

These models wrap the payloads returned by ``getMyName``,
``getMyDescription`` and ``getMyShortDescription``.

See: https://core.telegram.org/bots/api#botname
See: https://core.telegram.org/bots/api#botdescription
See: https://core.telegram.org/bots/api#botshortdescription
"""

from __future__ import annotations

from typing import Any

from .base import VarnaObject


class VarnaBotName(VarnaObject):
    """Represents the bot's name."""

    def __init__(self, data: dict[str, Any]) -> None:
        super().__init__(data)
        self.name: str = data['name']


class VarnaBotDescription(VarnaObject):
    """Represents the bot's description."""

    def __init__(self, data: dict[str, Any]) -> None:
        super().__init__(data)
        self.description: str = data['description']


class VarnaBotShortDescription(VarnaObject):
    """Represents the bot's short description."""

    def __init__(self, data: dict[str, Any]) -> None:
        super().__init__(data)
        self.short_description: str = data['short_description']
