"""Telegram photo size model.

See: https://core.telegram.org/bots/api#photosize
"""

from __future__ import annotations

from typing import Any, Optional

from varna.client import VarnaClient

from .base import VarnaObject
from .file import VarnaFile


class VarnaPhotoSize(VarnaObject):
    """Represents one size of a photo or a file/sticker thumbnail."""

    def __init__(
        self,
        data: dict[str, Any],
        client: Optional[VarnaClient] = None,
    ) -> None:
        super().__init__(data)

        # ``file_id`` is the only field required to download or reuse the
        # photo. The remaining fields are optional here so that partial
        # payloads (for example in tests) can still be wrapped.
        self.file_id: str = data['file_id']
        self.file_unique_id: Optional[str] = data.get('file_unique_id')
        self.width: Optional[int] = data.get('width')
        self.height: Optional[int] = data.get('height')
        self.file_size: Optional[int] = data.get('file_size')

        # Object used to download the photo. It must provide an async
        # ``get_file(file_id)`` method.
        self.client: Optional[VarnaClient] = client

    @property
    def area(self) -> int:
        """Return the photo area in pixels (width × height).

        Missing dimensions are treated as ``0``.
        """
        return (self.width or 0) * (self.height or 0)

    async def get_file(self) -> VarnaFile:
        """Return information about this photo file.

        See: https://core.telegram.org/bots/api#getfile

        Raises:
            RuntimeError: If this photo size has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot get file: this VarnaPhotoSize has no client attached'
            )

        result = await self.client.get_file(self.file_id)
        return VarnaFile(result, client=self.client)

    async def download(self) -> bytes:
        """Download this photo size and return its contents as ``bytes``."""
        file = await self.get_file()
        return await file.download()
