"""Telegram Video model.

See: https://core.telegram.org/bots/api#video
"""

from __future__ import annotations

from typing import Any

from varna._protocols import BotLike

from .base import VarnaObject
from .file import VarnaFile
from .photo import VarnaPhotoSize


class VarnaVideo(VarnaObject):
    """Represents a video file."""

    def __init__(
        self,
        data: dict[str, Any],
        bot: BotLike | None = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.file_id: str = data['file_id']
        self.file_unique_id: str = data['file_unique_id']
        self.width: int = data['width']
        self.height: int = data['height']
        self.duration: int = data['duration']

        # Optional fields.
        self.thumbnail: VarnaPhotoSize | None = (
            VarnaPhotoSize(data['thumbnail'], bot=bot)
            if 'thumbnail' in data
            else None
        )
        self.cover: list[VarnaPhotoSize] | None = (
            [VarnaPhotoSize(item, bot=bot) for item in data['cover']]
            if 'cover' in data
            else None
        )
        self.start_timestamp: int | None = data.get('start_timestamp')
        self.file_name: str | None = data.get('file_name')
        self.mime_type: str | None = data.get('mime_type')
        self.file_size: int | None = data.get('file_size')

        # Object used to download the video file. It must provide an async
        # ``get_file(file_id)`` method.
        self.bot: BotLike | None = bot

    async def get_file(self) -> VarnaFile:
        """Return information about this video file.

        See: https://core.telegram.org/bots/api#getfile

        Raises:
            RuntimeError: If this video has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot get file: this VarnaVideo has no bot attached'
            )

        return await self.bot.get_file(self.file_id)

    async def download(self) -> bytes:
        """Download this video file and return its contents as ``bytes``."""
        file = await self.get_file()
        return await file.download()
