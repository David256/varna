"""Telegram Voice model.

See: https://core.telegram.org/bots/api#voice
"""

from __future__ import annotations

from typing import Any, Optional

from varna._protocols import BotLike

from .base import VarnaObject
from .file import VarnaFile


class VarnaVoice(VarnaObject):
    """Represents a voice note."""

    def __init__(
        self,
        data: dict[str, Any],
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.file_id: str = data['file_id']
        self.file_unique_id: str = data['file_unique_id']
        self.duration: int = data['duration']

        # Optional fields.
        self.mime_type: Optional[str] = data.get('mime_type')
        self.file_size: Optional[int] = data.get('file_size')

        # Object used to download the voice note. It must provide an async
        # ``get_file(file_id)`` method.
        self.bot: Optional[BotLike] = bot

    async def get_file(self) -> VarnaFile:
        """Return information about this voice note file.

        See: https://core.telegram.org/bots/api#getfile

        Raises:
            RuntimeError: If this voice note has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot get file: this VarnaVoice has no bot attached'
            )

        return await self.bot.get_file(self.file_id)

    async def download(self) -> bytes:
        """Download this voice note and return its contents as ``bytes``."""
        file = await self.get_file()
        return await file.download()
