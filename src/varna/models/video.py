"""Telegram Video model.

See: https://core.telegram.org/bots/api#video
"""

from __future__ import annotations

from typing import Any, Optional

from varna.client import VarnaClient

from .base import VarnaObject
from .file import VarnaFile
from .photo import VarnaPhotoSize


class VarnaVideo(VarnaObject):
    """Represents a video file."""

    def __init__(
        self,
        data: dict[str, Any],
        client: Optional[VarnaClient] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.file_id: str = data['file_id']
        self.file_unique_id: str = data['file_unique_id']
        self.width: int = data['width']
        self.height: int = data['height']
        self.duration: int = data['duration']

        # Optional fields.
        self.thumbnail: Optional[VarnaPhotoSize] = (
            VarnaPhotoSize(data['thumbnail'], client=client)
            if 'thumbnail' in data
            else None
        )
        self.cover: Optional[list[VarnaPhotoSize]] = (
            [VarnaPhotoSize(item, client=client) for item in data['cover']]
            if 'cover' in data
            else None
        )
        self.start_timestamp: Optional[int] = data.get('start_timestamp')
        self.file_name: Optional[str] = data.get('file_name')
        self.mime_type: Optional[str] = data.get('mime_type')
        self.file_size: Optional[int] = data.get('file_size')

        # Object used to download the video file. It must provide an async
        # ``get_file(file_id)`` method.
        self.client: Optional[VarnaClient] = client

    async def get_file(self) -> VarnaFile:
        """Return information about this video file.

        See: https://core.telegram.org/bots/api#getfile

        Raises:
            RuntimeError: If this video has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot get file: this VarnaVideo has no client attached'
            )

        result = await self.client.get_file(self.file_id)
        return VarnaFile(result, client=self.client)

    async def download(self) -> bytes:
        """Download this video file and return its contents as ``bytes``."""
        file = await self.get_file()
        return await file.download()
