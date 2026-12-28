"""Telegram inline query models.

See: https://core.telegram.org/bots/api#inline-mode
"""

from __future__ import annotations

from typing import Any

from varna._protocols import BotLike

from .base import VarnaObject
from .user import VarnaUser


def _serialize_value(value: Any) -> Any:
    """Recursively serialize objects that expose a ``to_dict`` method."""
    if hasattr(value, 'to_dict'):
        return value.to_dict()
    if isinstance(value, dict):
        return {key: _serialize_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize_value(item) for item in value]
    return value


class VarnaInlineQuery(VarnaObject):
    """Represents an incoming inline query.

    See: https://core.telegram.org/bots/api#inlinequery
    """

    def __init__(
        self,
        data: dict[str, Any],
        bot: BotLike | None = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.id: str = data['id']
        self.from_user: VarnaUser = VarnaUser(data['from'], bot=bot)
        self.query: str = data['query']
        self.offset: str = data['offset']

        # Optional fields.
        self.chat_type: str | None = data.get('chat_type')
        self.location: dict[str, Any] | None = data.get('location')

        # Object used to answer the inline query.
        self.bot: BotLike | None = bot

    async def answer(
        self,
        results: list[InlineQueryResult],
        *,
        cache_time: int | None = None,
        is_personal: bool | None = None,
        next_offset: str | None = None,
        button: InlineQueryResultsButton | None = None,
    ) -> bool:
        """Answer this inline query.

        See: https://core.telegram.org/bots/api#answerinlinequery

        Args:
            results: List of :class:`InlineQueryResult` objects (or any
                object with a ``to_dict`` method).
            cache_time: Maximum time in seconds the results may be cached.
            is_personal: Pass ``True`` to cache results only for this user.
            next_offset: Offset for the next page of results.
            button: Optional :class:`InlineQueryResultsButton`.

        Returns:
            ``True`` on success.

        Raises:
            RuntimeError: If this inline query has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot answer: this VarnaInlineQuery has no bot attached'
            )

        return await self.bot.answer_inline_query(
            inline_query_id=self.id,
            results=results,
            cache_time=cache_time,
            is_personal=is_personal,
            next_offset=next_offset,
            button=button,
        )


class InlineQueryResultsButton:
    """Represents a button shown above inline query results.

    See: https://core.telegram.org/bots/api#inlinequeryresultsbutton
    """

    def __init__(
        self,
        text: str,
        *,
        web_app: dict[str, Any] | None = None,
        start_parameter: str | None = None,
    ) -> None:
        """Create an inline query results button.

        Args:
            text: Label text on the button.
            web_app: Web App information to launch when pressed.
            start_parameter: ``start_parameter`` to forward to the bot.

        Raises:
            ValueError: If ``text`` is empty.
        """
        if not text:
            raise ValueError('button text must not be empty')

        self.text = text
        self.web_app = web_app
        self.start_parameter = start_parameter

    def to_dict(self) -> dict[str, Any]:
        """Serialize the button to its Bot API JSON representation."""
        data: dict[str, Any] = {'text': self.text}
        if self.web_app is not None:
            data['web_app'] = _serialize_value(self.web_app)
        if self.start_parameter is not None:
            data['start_parameter'] = self.start_parameter
        return data

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'


class InlineQueryResult:
    """Base class for every inline query result."""

    TYPE: str = ''
    _REQUIRED_FIELDS: tuple[str, ...] = ()
    _OPTIONAL_FIELDS: tuple[str, ...] = ()

    def __init__(self, id: str) -> None:
        """Create an inline query result with a unique id.

        Raises:
            ValueError: If ``id`` is empty.
        """
        if not id:
            raise ValueError('inline query result id must not be empty')

        self.id = id

    def to_dict(self) -> dict[str, Any]:
        """Serialize the result to its Bot API JSON representation."""
        data: dict[str, Any] = {'type': self.TYPE, 'id': self.id}

        for field in self._REQUIRED_FIELDS:
            data[field] = _serialize_value(getattr(self, field))

        for field in self._OPTIONAL_FIELDS:
            value = getattr(self, field, None)
            if value is not None:
                data[field] = _serialize_value(value)

        return data

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'


class InlineQueryResultCachedAudio(InlineQueryResult):
    """Represents a link to an MP3 audio file stored on Telegram servers.

    See: https://core.telegram.org/bots/api#inlinequeryresultcachedaudio
    """

    TYPE = 'audio'
    _REQUIRED_FIELDS = ('audio_file_id',)
    _OPTIONAL_FIELDS = (
        'caption',
        'parse_mode',
        'caption_entities',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        audio_file_id: str,
        *,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.audio_file_id = audio_file_id
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultCachedDocument(InlineQueryResult):
    """Represents a link to a document stored on Telegram servers.

    See: https://core.telegram.org/bots/api#inlinequeryresultcacheddocument
    """

    TYPE = 'document'
    _REQUIRED_FIELDS = ('title', 'document_file_id')
    _OPTIONAL_FIELDS = (
        'description',
        'caption',
        'parse_mode',
        'caption_entities',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        title: str,
        document_file_id: str,
        *,
        description: str | None = None,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.title = title
        self.document_file_id = document_file_id
        self.description = description
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultCachedGif(InlineQueryResult):
    """Represents a link to a GIF stored on Telegram servers.

    See: https://core.telegram.org/bots/api#inlinequeryresultcachedgif
    """

    TYPE = 'gif'
    _REQUIRED_FIELDS = ('gif_file_id',)
    _OPTIONAL_FIELDS = (
        'title',
        'caption',
        'parse_mode',
        'caption_entities',
        'show_caption_above_media',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        gif_file_id: str,
        *,
        title: str | None = None,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        show_caption_above_media: bool | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.gif_file_id = gif_file_id
        self.title = title
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultCachedMpeg4Gif(InlineQueryResult):
    """Represents a link to an MPEG4 GIF stored on Telegram servers.

    See: https://core.telegram.org/bots/api#inlinequeryresultcachedmpeg4gif
    """

    TYPE = 'mpeg4_gif'
    _REQUIRED_FIELDS = ('mpeg4_file_id',)
    _OPTIONAL_FIELDS = (
        'title',
        'caption',
        'parse_mode',
        'caption_entities',
        'show_caption_above_media',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        mpeg4_file_id: str,
        *,
        title: str | None = None,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        show_caption_above_media: bool | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.mpeg4_file_id = mpeg4_file_id
        self.title = title
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultCachedPhoto(InlineQueryResult):
    """Represents a link to a photo stored on Telegram servers.

    See: https://core.telegram.org/bots/api#inlinequeryresultcachedphoto
    """

    TYPE = 'photo'
    _REQUIRED_FIELDS = ('photo_file_id',)
    _OPTIONAL_FIELDS = (
        'title',
        'description',
        'caption',
        'parse_mode',
        'caption_entities',
        'show_caption_above_media',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        photo_file_id: str,
        *,
        title: str | None = None,
        description: str | None = None,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        show_caption_above_media: bool | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.photo_file_id = photo_file_id
        self.title = title
        self.description = description
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultCachedSticker(InlineQueryResult):
    """Represents a link to a sticker stored on Telegram servers.

    See: https://core.telegram.org/bots/api#inlinequeryresultcachedsticker
    """

    TYPE = 'sticker'
    _REQUIRED_FIELDS = ('sticker_file_id',)
    _OPTIONAL_FIELDS = ('reply_markup', 'input_message_content')

    def __init__(
        self,
        id: str,
        sticker_file_id: str,
        *,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.sticker_file_id = sticker_file_id
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultCachedVideo(InlineQueryResult):
    """Represents a link to a video stored on Telegram servers.

    See: https://core.telegram.org/bots/api#inlinequeryresultcachedvideo
    """

    TYPE = 'video'
    _REQUIRED_FIELDS = ('video_file_id', 'title')
    _OPTIONAL_FIELDS = (
        'description',
        'caption',
        'parse_mode',
        'caption_entities',
        'show_caption_above_media',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        video_file_id: str,
        title: str,
        *,
        description: str | None = None,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        show_caption_above_media: bool | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.video_file_id = video_file_id
        self.title = title
        self.description = description
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultCachedVoice(InlineQueryResult):
    """Represents a link to a voice message stored on Telegram servers.

    See: https://core.telegram.org/bots/api#inlinequeryresultcachedvoice
    """

    TYPE = 'voice'
    _REQUIRED_FIELDS = ('voice_file_id', 'title')
    _OPTIONAL_FIELDS = (
        'caption',
        'parse_mode',
        'caption_entities',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        voice_file_id: str,
        title: str,
        *,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.voice_file_id = voice_file_id
        self.title = title
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultArticle(InlineQueryResult):
    """Represents a link to an article or web page.

    See: https://core.telegram.org/bots/api#inlinequeryresultarticle
    """

    TYPE = 'article'
    _REQUIRED_FIELDS = ('title', 'input_message_content')
    _OPTIONAL_FIELDS = (
        'url',
        'description',
        'thumbnail_url',
        'thumbnail_width',
        'thumbnail_height',
        'hide_url',
        'reply_markup',
    )

    def __init__(
        self,
        id: str,
        title: str,
        input_message_content: Any,
        *,
        url: str | None = None,
        description: str | None = None,
        thumbnail_url: str | None = None,
        thumbnail_width: int | None = None,
        thumbnail_height: int | None = None,
        hide_url: bool | None = None,
        reply_markup: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.title = title
        self.input_message_content = input_message_content
        self.url = url
        self.description = description
        self.thumbnail_url = thumbnail_url
        self.thumbnail_width = thumbnail_width
        self.thumbnail_height = thumbnail_height
        self.hide_url = hide_url
        self.reply_markup = reply_markup


class InlineQueryResultAudio(InlineQueryResult):
    """Represents a link to an MP3 audio file on the web.

    See: https://core.telegram.org/bots/api#inlinequeryresultaudio
    """

    TYPE = 'audio'
    _REQUIRED_FIELDS = ('audio_url', 'title')
    _OPTIONAL_FIELDS = (
        'caption',
        'parse_mode',
        'caption_entities',
        'performer',
        'audio_duration',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        audio_url: str,
        title: str,
        *,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        performer: str | None = None,
        audio_duration: int | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.audio_url = audio_url
        self.title = title
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.performer = performer
        self.audio_duration = audio_duration
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultContact(InlineQueryResult):
    """Represents a contact.

    See: https://core.telegram.org/bots/api#inlinequeryresultcontact
    """

    TYPE = 'contact'
    _REQUIRED_FIELDS = ('phone_number', 'first_name')
    _OPTIONAL_FIELDS = (
        'last_name',
        'vcard',
        'reply_markup',
        'input_message_content',
        'thumbnail_url',
        'thumbnail_width',
        'thumbnail_height',
    )

    def __init__(
        self,
        id: str,
        phone_number: str,
        first_name: str,
        *,
        last_name: str | None = None,
        vcard: str | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
        thumbnail_url: str | None = None,
        thumbnail_width: int | None = None,
        thumbnail_height: int | None = None,
    ) -> None:
        super().__init__(id)
        self.phone_number = phone_number
        self.first_name = first_name
        self.last_name = last_name
        self.vcard = vcard
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content
        self.thumbnail_url = thumbnail_url
        self.thumbnail_width = thumbnail_width
        self.thumbnail_height = thumbnail_height


class InlineQueryResultGame(InlineQueryResult):
    """Represents a game.

    See: https://core.telegram.org/bots/api#inlinequeryresultgame
    """

    TYPE = 'game'
    _REQUIRED_FIELDS = ('game_short_name',)
    _OPTIONAL_FIELDS = ('reply_markup',)

    def __init__(
        self,
        id: str,
        game_short_name: str,
        *,
        reply_markup: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.game_short_name = game_short_name
        self.reply_markup = reply_markup


class InlineQueryResultDocument(InlineQueryResult):
    """Represents a link to a document on the web.

    See: https://core.telegram.org/bots/api#inlinequeryresultdocument
    """

    TYPE = 'document'
    _REQUIRED_FIELDS = ('title', 'document_url', 'mime_type')
    _OPTIONAL_FIELDS = (
        'caption',
        'parse_mode',
        'caption_entities',
        'description',
        'reply_markup',
        'input_message_content',
        'thumbnail_url',
        'thumbnail_width',
        'thumbnail_height',
    )

    def __init__(
        self,
        id: str,
        title: str,
        document_url: str,
        mime_type: str,
        *,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        description: str | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
        thumbnail_url: str | None = None,
        thumbnail_width: int | None = None,
        thumbnail_height: int | None = None,
    ) -> None:
        super().__init__(id)
        self.title = title
        self.document_url = document_url
        self.mime_type = mime_type
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.description = description
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content
        self.thumbnail_url = thumbnail_url
        self.thumbnail_width = thumbnail_width
        self.thumbnail_height = thumbnail_height


class InlineQueryResultGif(InlineQueryResult):
    """Represents a link to a GIF on the web.

    See: https://core.telegram.org/bots/api#inlinequeryresultgif
    """

    TYPE = 'gif'
    _REQUIRED_FIELDS = ('gif_url', 'thumbnail_url')
    _OPTIONAL_FIELDS = (
        'gif_width',
        'gif_height',
        'gif_duration',
        'thumbnail_mime_type',
        'title',
        'caption',
        'parse_mode',
        'caption_entities',
        'show_caption_above_media',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        gif_url: str,
        thumbnail_url: str,
        *,
        gif_width: int | None = None,
        gif_height: int | None = None,
        gif_duration: int | None = None,
        thumbnail_mime_type: str | None = None,
        title: str | None = None,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        show_caption_above_media: bool | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.gif_url = gif_url
        self.thumbnail_url = thumbnail_url
        self.gif_width = gif_width
        self.gif_height = gif_height
        self.gif_duration = gif_duration
        self.thumbnail_mime_type = thumbnail_mime_type
        self.title = title
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultLocation(InlineQueryResult):
    """Represents a location on a map.

    See: https://core.telegram.org/bots/api#inlinequeryresultlocation
    """

    TYPE = 'location'
    _REQUIRED_FIELDS = ('latitude', 'longitude', 'title')
    _OPTIONAL_FIELDS = (
        'horizontal_accuracy',
        'live_period',
        'heading',
        'proximity_alert_radius',
        'reply_markup',
        'input_message_content',
        'thumbnail_url',
        'thumbnail_width',
        'thumbnail_height',
    )

    def __init__(
        self,
        id: str,
        latitude: float,
        longitude: float,
        title: str,
        *,
        horizontal_accuracy: float | None = None,
        live_period: int | None = None,
        heading: int | None = None,
        proximity_alert_radius: int | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
        thumbnail_url: str | None = None,
        thumbnail_width: int | None = None,
        thumbnail_height: int | None = None,
    ) -> None:
        super().__init__(id)
        self.latitude = latitude
        self.longitude = longitude
        self.title = title
        self.horizontal_accuracy = horizontal_accuracy
        self.live_period = live_period
        self.heading = heading
        self.proximity_alert_radius = proximity_alert_radius
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content
        self.thumbnail_url = thumbnail_url
        self.thumbnail_width = thumbnail_width
        self.thumbnail_height = thumbnail_height


class InlineQueryResultMpeg4Gif(InlineQueryResult):
    """Represents a link to an MPEG4 GIF on the web.

    See: https://core.telegram.org/bots/api#inlinequeryresultmpeg4gif
    """

    TYPE = 'mpeg4_gif'
    _REQUIRED_FIELDS = ('mpeg4_url', 'thumbnail_url')
    _OPTIONAL_FIELDS = (
        'mpeg4_width',
        'mpeg4_height',
        'mpeg4_duration',
        'thumbnail_mime_type',
        'title',
        'caption',
        'parse_mode',
        'caption_entities',
        'show_caption_above_media',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        mpeg4_url: str,
        thumbnail_url: str,
        *,
        mpeg4_width: int | None = None,
        mpeg4_height: int | None = None,
        mpeg4_duration: int | None = None,
        thumbnail_mime_type: str | None = None,
        title: str | None = None,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        show_caption_above_media: bool | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.mpeg4_url = mpeg4_url
        self.thumbnail_url = thumbnail_url
        self.mpeg4_width = mpeg4_width
        self.mpeg4_height = mpeg4_height
        self.mpeg4_duration = mpeg4_duration
        self.thumbnail_mime_type = thumbnail_mime_type
        self.title = title
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultPhoto(InlineQueryResult):
    """Represents a link to a photo on the web.

    See: https://core.telegram.org/bots/api#inlinequeryresultphoto
    """

    TYPE = 'photo'
    _REQUIRED_FIELDS = ('photo_url', 'thumbnail_url')
    _OPTIONAL_FIELDS = (
        'photo_width',
        'photo_height',
        'title',
        'description',
        'caption',
        'parse_mode',
        'caption_entities',
        'show_caption_above_media',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        photo_url: str,
        thumbnail_url: str,
        *,
        photo_width: int | None = None,
        photo_height: int | None = None,
        title: str | None = None,
        description: str | None = None,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        show_caption_above_media: bool | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.photo_url = photo_url
        self.thumbnail_url = thumbnail_url
        self.photo_width = photo_width
        self.photo_height = photo_height
        self.title = title
        self.description = description
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultVenue(InlineQueryResult):
    """Represents a venue.

    See: https://core.telegram.org/bots/api#inlinequeryresultvenue
    """

    TYPE = 'venue'
    _REQUIRED_FIELDS = ('latitude', 'longitude', 'title', 'address')
    _OPTIONAL_FIELDS = (
        'foursquare_id',
        'foursquare_type',
        'google_place_id',
        'google_place_type',
        'reply_markup',
        'input_message_content',
        'thumbnail_url',
        'thumbnail_width',
        'thumbnail_height',
    )

    def __init__(
        self,
        id: str,
        latitude: float,
        longitude: float,
        title: str,
        address: str,
        *,
        foursquare_id: str | None = None,
        foursquare_type: str | None = None,
        google_place_id: str | None = None,
        google_place_type: str | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
        thumbnail_url: str | None = None,
        thumbnail_width: int | None = None,
        thumbnail_height: int | None = None,
    ) -> None:
        super().__init__(id)
        self.latitude = latitude
        self.longitude = longitude
        self.title = title
        self.address = address
        self.foursquare_id = foursquare_id
        self.foursquare_type = foursquare_type
        self.google_place_id = google_place_id
        self.google_place_type = google_place_type
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content
        self.thumbnail_url = thumbnail_url
        self.thumbnail_width = thumbnail_width
        self.thumbnail_height = thumbnail_height


class InlineQueryResultVideo(InlineQueryResult):
    """Represents a link to a video on the web.

    See: https://core.telegram.org/bots/api#inlinequeryresultvideo
    """

    TYPE = 'video'
    _REQUIRED_FIELDS = ('video_url', 'mime_type', 'thumbnail_url', 'title')
    _OPTIONAL_FIELDS = (
        'caption',
        'parse_mode',
        'caption_entities',
        'show_caption_above_media',
        'video_width',
        'video_height',
        'video_duration',
        'description',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        video_url: str,
        mime_type: str,
        thumbnail_url: str,
        title: str,
        *,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        show_caption_above_media: bool | None = None,
        video_width: int | None = None,
        video_height: int | None = None,
        video_duration: int | None = None,
        description: str | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.video_url = video_url
        self.mime_type = mime_type
        self.thumbnail_url = thumbnail_url
        self.title = title
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.show_caption_above_media = show_caption_above_media
        self.video_width = video_width
        self.video_height = video_height
        self.video_duration = video_duration
        self.description = description
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content


class InlineQueryResultVoice(InlineQueryResult):
    """Represents a link to a voice message on the web.

    See: https://core.telegram.org/bots/api#inlinequeryresultvoice
    """

    TYPE = 'voice'
    _REQUIRED_FIELDS = ('voice_url', 'title')
    _OPTIONAL_FIELDS = (
        'caption',
        'parse_mode',
        'caption_entities',
        'voice_duration',
        'reply_markup',
        'input_message_content',
    )

    def __init__(
        self,
        id: str,
        voice_url: str,
        title: str,
        *,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[dict[str, Any]] | None = None,
        voice_duration: int | None = None,
        reply_markup: Any | None = None,
        input_message_content: Any | None = None,
    ) -> None:
        super().__init__(id)
        self.voice_url = voice_url
        self.title = title
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities
        self.voice_duration = voice_duration
        self.reply_markup = reply_markup
        self.input_message_content = input_message_content
