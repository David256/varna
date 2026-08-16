"""Telegram Voice model.

See: https://core.telegram.org/bots/api#voice
"""

from __future__ import annotations

from typing import Any, Optional

from varna.client import VarnaClient

from .base import VarnaObject
from .file import VarnaFile


class VarnaVoice(VarnaObject):
    """Represents a voice note."""

    def __init__(
        self,
        data: dict[str, Any],
        client: Optional[VarnaClient] = None,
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
        self.client: Optional[VarnaClient] = client

    async def get_file(self) -> VarnaFile:
        """Return information about this voice note file.

        See: https://core.telegram.org/bots/api#getfile

        Raises:
            RuntimeError: If this voice note has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot get file: this VarnaVoice has no client attached'
            )

        result = await self.client.get_file(self.file_id)
        return VarnaFile(result, client=self.client)

    async def download(self) -> bytes:
        """Download this voice note and return its contents as ``bytes``."""
        file = await self.get_file()
        return await file.download()
