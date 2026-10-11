"""Telegram Sticker model.

See: https://core.telegram.org/bots/api#sticker
"""

from __future__ import annotations

from typing import Any, Optional

from varna._protocols import BotLike

from .base import VarnaObject
from .file import VarnaFile
from .mask_position import VarnaMaskPosition
from .photo import VarnaPhotoSize


class VarnaSticker(VarnaObject):
    """Represents a sticker.

    The sticker ``type`` is independent of its format, which is determined by
    the ``is_animated`` and ``is_video`` fields.
    """

    def __init__(
        self,
        data: dict[str, Any],
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.file_id: str = data['file_id']
        self.file_unique_id: str = data['file_unique_id']
        self.type: str = data['type']
        self.width: int = data['width']
        self.height: int = data['height']
        self.is_animated: bool = data['is_animated']
        self.is_video: bool = data['is_video']

        # Optional fields.
        self.thumbnail: Optional[VarnaPhotoSize] = (
            VarnaPhotoSize(data['thumbnail'], bot=bot)
            if 'thumbnail' in data
            else None
        )
        self.emoji: Optional[str] = data.get('emoji')
        self.set_name: Optional[str] = data.get('set_name')
        self.premium_animation: Optional[VarnaFile] = (
            VarnaFile(data['premium_animation'], bot=bot)
            if 'premium_animation' in data
            else None
        )
        self.mask_position: Optional[VarnaMaskPosition] = (
            VarnaMaskPosition(data['mask_position'])
            if 'mask_position' in data
            else None
        )
        self.custom_emoji_id: Optional[str] = data.get('custom_emoji_id')
        self.needs_repainting: Optional[bool] = data.get('needs_repainting')
        self.file_size: Optional[int] = data.get('file_size')

        # Object used to download the sticker file. It must provide an async
        # ``get_file(file_id)`` method.
        self.bot: Optional[BotLike] = bot

    async def get_file(self) -> VarnaFile:
        """Return information about this sticker file.

        See: https://core.telegram.org/bots/api#getfile

        Raises:
            RuntimeError: If this sticker has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot get file: this VarnaSticker has no bot attached'
            )

        return await self.bot.get_file(self.file_id)

    async def download(self) -> bytes:
        """Download this sticker and return its contents as ``bytes``."""
        file = await self.get_file()
        return await file.download()
