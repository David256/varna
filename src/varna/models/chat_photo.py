"""Telegram chat photo model.

See: https://core.telegram.org/bots/api#chatphoto
"""

from __future__ import annotations

from typing import Any, Optional

from varna._protocols import BotLike

from .base import VarnaObject
from .file import VarnaFile


class VarnaChatPhoto(VarnaObject):
    """Represents a chat photo.

    Exposes the small (160×160) and big (640×640) variants, which can both be
    downloaded when a bot is attached.
    """

    def __init__(
        self,
        data: dict[str, Any],
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.small_file_id: str = data['small_file_id']
        self.small_file_unique_id: str = data['small_file_unique_id']
        self.big_file_id: str = data['big_file_id']
        self.big_file_unique_id: str = data['big_file_unique_id']

        # Object used to download the photo files. It must provide an async
        # ``get_file(file_id)`` method.
        self.bot: Optional[BotLike] = bot

    async def _get_file(self, file_id: str) -> VarnaFile:
        """Return the :class:`VarnaFile` for ``file_id`` via the bot."""
        if self.bot is None:
            raise RuntimeError(
                'cannot get file: this VarnaChatPhoto has no bot attached'
            )

        return await self.bot.get_file(file_id)

    async def get_small_file(self) -> VarnaFile:
        """Return information about the small (160×160) photo."""
        return await self._get_file(self.small_file_id)

    async def get_big_file(self) -> VarnaFile:
        """Return information about the big (640×640) photo."""
        return await self._get_file(self.big_file_id)

    async def download_small(self) -> bytes:
        """Download the small (160×160) photo and return its contents."""
        file = await self.get_small_file()
        return await file.download()

    async def download_big(self) -> bytes:
        """Download the big (640×640) photo and return its contents."""
        file = await self.get_big_file()
        return await file.download()
