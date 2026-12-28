"""Telegram Audio model.

See: https://core.telegram.org/bots/api#audio
"""

from __future__ import annotations

from typing import Any

from varna._protocols import BotLike

from .base import VarnaObject
from .file import VarnaFile
from .photo import VarnaPhotoSize


class VarnaAudio(VarnaObject):
    """Represents an audio file to be treated as music by Telegram clients."""

    def __init__(
        self,
        data: dict[str, Any],
        bot: BotLike | None = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.file_id: str = data['file_id']
        self.file_unique_id: str = data['file_unique_id']
        self.duration: int = data['duration']

        # Optional fields.
        self.performer: str | None = data.get('performer')
        self.title: str | None = data.get('title')
        self.file_name: str | None = data.get('file_name')
        self.mime_type: str | None = data.get('mime_type')
        self.file_size: int | None = data.get('file_size')
        self.thumbnail: VarnaPhotoSize | None = (
            VarnaPhotoSize(data['thumbnail'], bot=bot)
            if 'thumbnail' in data
            else None
        )

        # Object used to download the audio file. It must provide an async
        # ``get_file(file_id)`` method.
        self.bot: BotLike | None = bot

    async def get_file(self) -> VarnaFile:
        """Return information about this audio file.

        See: https://core.telegram.org/bots/api#getfile

        Raises:
            RuntimeError: If this audio has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot get file: this VarnaAudio has no bot attached'
            )

        return await self.bot.get_file(self.file_id)

    async def download(self) -> bytes:
        """Download this audio file and return its contents as ``bytes``."""
        file = await self.get_file()
        return await file.download()
