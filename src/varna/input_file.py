"""Local file upload helper.

The Telegram Bot API accepts uploaded files as ``multipart/form-data`` bodies.
:class:`InputFile` wraps a local file so the client can encode it correctly.

Reference: https://core.telegram.org/bots/api#sending-files
"""

from __future__ import annotations

import io
import mimetypes
import os
from typing import BinaryIO, Optional, Union

from PIL import Image


def to_input_file(
    value: Union[bytes, bytearray, InputFile, Image.Image],
    *,
    filename: Optional[str] = None,
    content_type: Optional[str] = None,
    quality: int = 95,
    extension: Optional[str] = None,
) -> InputFile:
    """Convert in-memory image data into an :class:`InputFile`.

    ``value`` may be raw ``bytes``/``bytearray`` or a Pillow
    :class:`PIL.Image.Image`. Pillow images are converted to RGB and encoded
    as JPEG. Existing :class:`InputFile` instances are returned unchanged.

    Args:
        value: The image bytes or Pillow image object.
        filename: Optional file name sent to Telegram. Defaults to
            ``photo.jpg``.
        content_type: Optional MIME type. Defaults to a guess based on the
            file name.
        quality: JPEG quality used when encoding a Pillow image (1-100).
        extension: Optional file extension (and save format) used for
            Pillow images when ``filename`` is not given. Defaults to
            ``jpg`` (JPEG).

    Returns:
        An :class:`InputFile` wrapping the image data.

    Raises:
        TypeError: If ``value`` is not bytes nor a Pillow image.
    """
    if isinstance(value, InputFile):
        return value

    if isinstance(value, (bytes, bytearray)):
        return InputFile(
            bytes(value),
            filename=filename,
            content_type=content_type,
        )

    if isinstance(value, Image.Image):
        return _pillow_to_input_file(
            value,
            filename=filename,
            content_type=content_type,
            quality=quality,
            extension=extension,
        )

    raise TypeError(
        f'unsupported image source: {type(value).__name__!r}'
    )


def _pillow_to_input_file(
    image: Image.Image,
    *,
    filename: Optional[str] = None,
    content_type: Optional[str] = None,
    quality: int = 95,
    extension: Optional[str] = None,
) -> InputFile:
    """Serialize a Pillow image into an :class:`InputFile`.

    The image is converted to RGB and saved in the format derived from
    ``extension`` (JPEG by default).
    """
    ext = (extension or 'jpg').lstrip('.').lower()
    image_format = Image.registered_extensions().get(f'.{ext}', ext.upper())

    if filename is None:
        filename = f'photo.{ext}'

    buffer = io.BytesIO()
    image.convert('RGB').save(buffer, image_format, quality=quality)

    return InputFile(
        buffer.getvalue(),
        filename=filename,
        content_type=content_type,
    )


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
        source: Union[str, os.PathLike, bytes, bytearray, BinaryIO],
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


# A photo accepted by ``send_photo``: a ``file_id``/URL string, an
# :class:`InputFile`, raw bytes, or a Pillow image.
PhotoInput = Union[str, InputFile, bytes, bytearray, Image.Image]
