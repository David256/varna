"""Telegram File model.

See: https://core.telegram.org/bots/api#file
"""

from __future__ import annotations

from typing import Any, Optional

from varna.client import VarnaClient

from .base import VarnaObject


class VarnaFile(VarnaObject):
    """Represents a file ready to be downloaded.

    Instances are usually produced by :meth:`VarnaClient.get_file` or
    :meth:`VarnaPhotoSize.get_file`.
    """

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
        self.file_size: Optional[int] = data.get('file_size')
        self.file_path: Optional[str] = data.get('file_path')

        # Object used to download the file. It must provide an async
        # ``download_file(file_path)`` method.
        self.client: Optional[VarnaClient] = client

    @property
    def can_download(self) -> bool:
        """True if this file can be downloaded (path and client present)."""
        return self.file_path is not None and self.client is not None

    async def download(self) -> bytes:
        """Download this file and return its contents as ``bytes``.

        Returns:
            The downloaded file contents.

        Raises:
            RuntimeError: If this file has no client attached or no
                ``file_path``.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot download: this VarnaFile has no client attached'
            )
        if self.file_path is None:
            raise RuntimeError(
                'cannot download: this VarnaFile has no file_path'
            )

        return await self.client.download_file(self.file_path)
