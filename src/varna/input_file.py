"""Local file upload helper.

The Telegram Bot API accepts uploaded files as ``multipart/form-data`` bodies.
:class:`InputFile` wraps a local file so the client can encode it correctly.

Reference: https://core.telegram.org/bots/api#sending-files
"""

from __future__ import annotations

import mimetypes
import os
from typing import Any, Optional


class InputFile:
    """A local file to upload to the Telegram Bot API.

    ``source`` may be:

    - a filesystem path (``str`` or :class:`os.PathLike`),
    - raw ``bytes`` (or ``bytearray``), or
    - a binary file-like object exposing ``read()``.

    The file contents are read lazily when the request is encoded, so the
    source does not need to be fully loaded in memory beforehand (except for
    ``bytes`` sources, which are already in memory).

    Args:
        source: The file path, bytes, or file-like object to upload.
        filename: Optional file name sent to Telegram. Defaults to the
            source file name (or ``file`` when it cannot be inferred).
        content_type: Optional MIME type. Defaults to a guess based on the
            file name, falling back to ``application/octet-stream``.
    """

    def __init__(
        self,
        source: Any,
        *,
        filename: Optional[str] = None,
        content_type: Optional[str] = None,
    ) -> None:
        self._source = source
        self._filename = filename
        self._content_type = content_type

    @property
    def filename(self) -> str:
        """Return the file name sent to Telegram."""
        if self._filename is not None:
            return self._filename

        if isinstance(self._source, (bytes, bytearray)):
            return 'file'

        if isinstance(self._source, (str, os.PathLike)):
            return os.path.basename(os.fspath(self._source)) or 'file'

        name = getattr(self._source, 'name', None)
        if isinstance(name, str) and name:
            return os.path.basename(name)

        return 'file'

    @property
    def content_type(self) -> str:
        """Return the MIME type sent to Telegram."""
        if self._content_type is not None:
            return self._content_type

        guessed, _ = mimetypes.guess_type(self.filename)
        return guessed or 'application/octet-stream'

    def read(self) -> bytes:
        """Read and return the file contents as ``bytes``."""
        source = self._source

        if isinstance(source, (bytes, bytearray)):
            return bytes(source)

        if isinstance(source, (str, os.PathLike)):
            with open(source, 'rb') as file_obj:
                return file_obj.read()

        return source.read()

    def __repr__(self) -> str:
        return f'{type(self).__name__}(filename={self.filename!r})'
