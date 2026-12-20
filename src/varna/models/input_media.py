"""Telegram input media models.

``InputMedia`` is a discriminated union describing the content of a media
message to be sent. The specialized classes below serialize to the payloads
accepted by ``sendMediaGroup`` (and other media-sending methods) through
:meth:`to_dict`.

Reference: https://core.telegram.org/bots/api#inputmedia
"""

from __future__ import annotations

from typing import Any, Optional, Union

from varna.input_file import InputFile

# A media source: a ``file_id``, an HTTP URL, or a local :class:`InputFile`.
MediaSource = Union[str, InputFile]


def _non_empty(value: str, field: str) -> None:
    """Raise ``ValueError`` when ``value`` is an empty string."""
    if isinstance(value, str) and not value:
        raise ValueError(f'{field} must not be empty')


class InputMedia:
    """Base class for every input media type."""

    TYPE = ''

    def to_dict(self) -> dict[str, Any]:
        """Serialize the input media to its Bot API JSON representation."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> InputMedia:
        """Build the matching specialized type from a raw API payload.

        Raises:
            ValueError: If ``data['type']`` is not a supported media type.
        """
        media_type = data.get('type')
        if media_type == 'photo':
            return InputMediaPhoto(
                data['media'],
                caption=data.get('caption'),
                parse_mode=data.get('parse_mode'),
                caption_entities=data.get('caption_entities'),
                show_caption_above_media=data.get('show_caption_above_media'),
                has_spoiler=data.get('has_spoiler'),
            )
        if media_type == 'video':
            return InputMediaVideo(
                data['media'],
                thumbnail=data.get('thumbnail'),
                cover=data.get('cover'),
                start_timestamp=data.get('start_timestamp'),
                caption=data.get('caption'),
                parse_mode=data.get('parse_mode'),
                caption_entities=data.get('caption_entities'),
                show_caption_above_media=data.get('show_caption_above_media'),
                width=data.get('width'),
                height=data.get('height'),
                duration=data.get('duration'),
                supports_streaming=data.get('supports_streaming'),
                has_spoiler=data.get('has_spoiler'),
            )
        if media_type == 'audio':
            return InputMediaAudio(
                data['media'],
                thumbnail=data.get('thumbnail'),
                caption=data.get('caption'),
                parse_mode=data.get('parse_mode'),
                caption_entities=data.get('caption_entities'),
                duration=data.get('duration'),
                performer=data.get('performer'),
                title=data.get('title'),
            )
        if media_type == 'document':
            return InputMediaDocument(
                data['media'],
                thumbnail=data.get('thumbnail'),
                caption=data.get('caption'),
                parse_mode=data.get('parse_mode'),
                caption_entities=data.get('caption_entities'),
                disable_content_type_detection=data.get(
                    'disable_content_type_detection'
                ),
            )
        if media_type == 'live_photo':
            return InputMediaLivePhoto(
                data['media'],
                data['photo'],
                caption=data.get('caption'),
                parse_mode=data.get('parse_mode'),
                caption_entities=data.get('caption_entities'),
                show_caption_above_media=data.get('show_caption_above_media'),
                has_spoiler=data.get('has_spoiler'),
            )
        raise ValueError(f'unsupported input media type: {media_type!r}')

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'


class InputMediaPhoto(InputMedia):
    """A photo to be sent as part of an album."""

    TYPE = 'photo'

    def __init__(
        self,
        media: MediaSource,
        *,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[dict[str, Any]]] = None,
        show_caption_above_media: Optional[bool] = None,
        has_spoiler: Optional[bool] = None,
    ) -> None:
        """Create an input photo.

        Args:
            media: A ``file_id``, an HTTP URL, or an :class:`InputFile`.
            caption: Optional caption, 0-1024 characters.
            parse_mode: Optional caption parse mode.
            caption_entities: Optional list of caption entities.
            show_caption_above_media: Show the caption above the media.
            has_spoiler: Cover the photo with a spoiler animation.

        Raises:
            ValueError: If ``media`` is an empty string.
        """
        _non_empty(media, 'media')
        self.media = media
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.has_spoiler = has_spoiler

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {'type': self.TYPE, 'media': self.media}
        if self.caption is not None:
            data['caption'] = self.caption
        if self.parse_mode is not None:
            data['parse_mode'] = self.parse_mode
        if self.caption_entities is not None:
            data['caption_entities'] = self.caption_entities
        if self.show_caption_above_media is not None:
            data['show_caption_above_media'] = self.show_caption_above_media
        if self.has_spoiler is not None:
            data['has_spoiler'] = self.has_spoiler
        return data


class InputMediaVideo(InputMedia):
    """A video to be sent as part of an album."""

    TYPE = 'video'

    def __init__(
        self,
        media: MediaSource,
        *,
        thumbnail: Optional[MediaSource] = None,
        cover: Optional[MediaSource] = None,
        start_timestamp: Optional[int] = None,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[dict[str, Any]]] = None,
        show_caption_above_media: Optional[bool] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        duration: Optional[int] = None,
        supports_streaming: Optional[bool] = None,
        has_spoiler: Optional[bool] = None,
    ) -> None:
        """Create an input video.

        Args:
            media: A ``file_id``, an HTTP URL, or an :class:`InputFile`.
            thumbnail: Optional thumbnail, ``file_id``/URL/:class:`InputFile`.
            cover: Optional video cover, ``file_id``/URL/:class:`InputFile`.
            start_timestamp: Optional start timestamp for the video.
            caption: Optional caption, 0-1024 characters.
            parse_mode: Optional caption parse mode.
            caption_entities: Optional list of caption entities.
            show_caption_above_media: Show the caption above the media.
            width: Optional video width.
            height: Optional video height.
            duration: Optional video duration in seconds.
            supports_streaming: Suitable for streaming.
            has_spoiler: Cover the video with a spoiler animation.

        Raises:
            ValueError: If ``media`` is an empty string.
        """
        _non_empty(media, 'media')
        self.media = media
        self.thumbnail = thumbnail
        self.cover = cover
        self.start_timestamp = start_timestamp
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.width = width
        self.height = height
        self.duration = duration
        self.supports_streaming = supports_streaming
        self.has_spoiler = has_spoiler

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {'type': self.TYPE, 'media': self.media}
        for field in (
            'thumbnail',
            'cover',
            'start_timestamp',
            'caption',
            'parse_mode',
            'caption_entities',
            'show_caption_above_media',
            'width',
            'height',
            'duration',
            'supports_streaming',
            'has_spoiler',
        ):
            value = getattr(self, field)
            if value is not None:
                data[field] = value
        return data


class InputMediaAudio(InputMedia):
    """An audio file to be sent as part of an album."""

    TYPE = 'audio'

    def __init__(
        self,
        media: MediaSource,
        *,
        thumbnail: Optional[MediaSource] = None,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[dict[str, Any]]] = None,
        duration: Optional[int] = None,
        performer: Optional[str] = None,
        title: Optional[str] = None,
    ) -> None:
        """Create an input audio file.

        Args:
            media: A ``file_id``, an HTTP URL, or an :class:`InputFile`.
            thumbnail: Optional thumbnail, ``file_id``/URL/:class:`InputFile`.
            caption: Optional caption, 0-1024 characters.
            parse_mode: Optional caption parse mode.
            caption_entities: Optional list of caption entities.
            duration: Optional duration in seconds.
            performer: Optional performer.
            title: Optional title.

        Raises:
            ValueError: If ``media`` is an empty string.
        """
        _non_empty(media, 'media')
        self.media = media
        self.thumbnail = thumbnail
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.duration = duration
        self.performer = performer
        self.title = title

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {'type': self.TYPE, 'media': self.media}
        for field in (
            'thumbnail',
            'caption',
            'parse_mode',
            'caption_entities',
            'duration',
            'performer',
            'title',
        ):
            value = getattr(self, field)
            if value is not None:
                data[field] = value
        return data


class InputMediaDocument(InputMedia):
    """A general file to be sent as part of an album."""

    TYPE = 'document'

    def __init__(
        self,
        media: MediaSource,
        *,
        thumbnail: Optional[MediaSource] = None,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[dict[str, Any]]] = None,
        disable_content_type_detection: Optional[bool] = None,
    ) -> None:
        """Create an input document.

        Args:
            media: A ``file_id``, an HTTP URL, or an :class:`InputFile`.
            thumbnail: Optional thumbnail, ``file_id``/URL/:class:`InputFile`.
            caption: Optional caption, 0-1024 characters.
            parse_mode: Optional caption parse mode.
            caption_entities: Optional list of caption entities.
            disable_content_type_detection: Disable server-side content type
                detection (always ``True`` in an album).

        Raises:
            ValueError: If ``media`` is an empty string.
        """
        _non_empty(media, 'media')
        self.media = media
        self.thumbnail = thumbnail
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.disable_content_type_detection = disable_content_type_detection

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {'type': self.TYPE, 'media': self.media}
        for field in (
            'thumbnail',
            'caption',
            'parse_mode',
            'caption_entities',
            'disable_content_type_detection',
        ):
            value = getattr(self, field)
            if value is not None:
                data[field] = value
        return data


class InputMediaLivePhoto(InputMedia):
    """A live photo to be sent as part of an album."""

    TYPE = 'live_photo'

    def __init__(
        self,
        media: MediaSource,
        photo: MediaSource,
        *,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[dict[str, Any]]] = None,
        show_caption_above_media: Optional[bool] = None,
        has_spoiler: Optional[bool] = None,
    ) -> None:
        """Create an input live photo.

        Args:
            media: The video of the live photo; a ``file_id`` or an
                :class:`InputFile` (URLs are not supported).
            photo: The static photo; a ``file_id`` or an
                :class:`InputFile` (URLs are not supported).
            caption: Optional caption, 0-1024 characters.
            parse_mode: Optional caption parse mode.
            caption_entities: Optional list of caption entities.
            show_caption_above_media: Show the caption above the media.
            has_spoiler: Cover the live photo with a spoiler animation.

        Raises:
            ValueError: If ``media`` or ``photo`` is an empty string.
        """
        _non_empty(media, 'media')
        _non_empty(photo, 'photo')
        self.media = media
        self.photo = photo
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.has_spoiler = has_spoiler

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            'type': self.TYPE,
            'media': self.media,
            'photo': self.photo,
        }
        for field in (
            'caption',
            'parse_mode',
            'caption_entities',
            'show_caption_above_media',
            'has_spoiler',
        ):
            value = getattr(self, field)
            if value is not None:
                data[field] = value
        return data
