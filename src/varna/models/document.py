"""Telegram Document model.

See: https://core.telegram.org/bots/api#document
"""

from __future__ import annotations

from typing import Any, Optional

from varna.client import VarnaClient

from .base import VarnaObject
from .file import VarnaFile
from .photo import VarnaPhotoSize


class VarnaDocument(VarnaObject):
    """Represents a general file (as opposed to photos and voice messages)."""

    def __init__(
        self,
        data: dict[str, Any],
        client: Optional[VarnaClient] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.file_id: str = data['file_id']
        self.file_unique_id: str = data['file_unique_id']

        # Optional fields.
        self.thumbnail: Optional[VarnaPhotoSize] = (
            VarnaPhotoSize(data['thumbnail'], client=client)
            if 'thumbnail' in data
            else None
        )
        self.file_name: Optional[str] = data.get('file_name')
        self.mime_type: Optional[str] = data.get('mime_type')
        self.file_size: Optional[int] = data.get('file_size')

        # Object used to download the document. It must provide an async
        # ``get_file(file_id)`` method.
        self.client: Optional[VarnaClient] = client

    async def get_file(self) -> VarnaFile:
        """Return information about this document file.

        See: https://core.telegram.org/bots/api#getfile

        Raises:
            RuntimeError: If this document has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot get file: this VarnaDocument has no client attached'
            )

        result = await self.client.get_file(self.file_id)
        return VarnaFile(result, client=self.client)

    async def download(self) -> bytes:
        """Download this document and return its contents as ``bytes``."""
        file = await self.get_file()
        return await file.download()
