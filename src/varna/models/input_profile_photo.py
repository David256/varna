"""Telegram input profile photo models.

``InputProfilePhoto`` is a discriminated union describing a profile photo to
set. The specialized classes below serialize to the payloads accepted by
``setMyProfilePhoto`` through :meth:`to_dict`.

Reference: https://core.telegram.org/bots/api#inputprofilephoto
"""

from __future__ import annotations

from typing import Any, Optional

from varna.input_file import InputFile


class InputProfilePhoto:
    """Base class for every input profile photo type."""

    TYPE = ''

    def to_dict(self) -> dict[str, Any]:
        """Serialize the profile photo to its Bot API JSON representation."""
        raise NotImplementedError

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'


class InputProfilePhotoStatic(InputProfilePhoto):
    """A static profile photo in the .JPG format."""

    TYPE = 'static'

    def __init__(self, photo: InputFile) -> None:
        """Create a static profile photo.

        Profile photos can't be reused and can only be uploaded as a new
        file, so ``photo`` must be a local :class:`InputFile`.
        """
        self.photo = photo

    def to_dict(self) -> dict[str, Any]:
        """Serialize to ``{'type': 'static', 'photo': ...}``."""
        return {'type': self.TYPE, 'photo': self.photo}


class InputProfilePhotoAnimated(InputProfilePhoto):
    """An animated profile photo in the MPEG4 format."""

    TYPE = 'animated'

    def __init__(
        self,
        animation: InputFile,
        *,
        main_frame_timestamp: Optional[float] = None,
    ) -> None:
        """Create an animated profile photo.

        Profile photos can't be reused and can only be uploaded as a new
        file, so ``animation`` must be a local :class:`InputFile`.

        Args:
            animation: The animated profile photo as an :class:`InputFile`.
            main_frame_timestamp: Optional timestamp (in seconds) of the
                frame used as the static profile photo. Defaults to ``0.0``.
        """
        self.animation = animation
        self.main_frame_timestamp = main_frame_timestamp

    def to_dict(self) -> dict[str, Any]:
        """Serialize to ``{'type': 'animated', 'animation': ...}``."""
        data: dict[str, Any] = {
            'type': self.TYPE,
            'animation': self.animation,
        }
        if self.main_frame_timestamp is not None:
            data['main_frame_timestamp'] = self.main_frame_timestamp
        return data
