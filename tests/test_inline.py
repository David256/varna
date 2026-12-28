"""Tests for inline query models and dispatch (offline)."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from varna.bot import VarnaBot
from varna.client import VarnaClient
from varna.event import EventHandler, EventType
from varna.models import (
    InlineQueryResult,
    InlineQueryResultArticle,
    InlineQueryResultAudio,
    InlineQueryResultCachedAudio,
    InlineQueryResultCachedDocument,
    InlineQueryResultCachedGif,
    InlineQueryResultCachedMpeg4Gif,
    InlineQueryResultCachedPhoto,
    InlineQueryResultCachedSticker,
    InlineQueryResultCachedVideo,
    InlineQueryResultCachedVoice,
    InlineQueryResultContact,
    InlineQueryResultDocument,
    InlineQueryResultGame,
    InlineQueryResultGif,
    InlineQueryResultLocation,
    InlineQueryResultMpeg4Gif,
    InlineQueryResultPhoto,
    InlineQueryResultsButton,
    InlineQueryResultVenue,
    InlineQueryResultVideo,
    InlineQueryResultVoice,
    VarnaInlineQuery,
    VarnaUpdate,
)

FULL_INLINE_JSON = {
    'id': 'iq1',
    'from': {
        'id': 42,
        'is_bot': False,
        'first_name': 'Ada',
        'username': 'ada',
    },
    'query': 'varna',
    'offset': '',
    'chat_type': 'private',
    'location': {'latitude': 1.0, 'longitude': 2.0},
}


class TestVarnaInlineQuery:
    def test_parses_full_inline_query(self):
        inline_query = VarnaInlineQuery(FULL_INLINE_JSON)

        assert inline_query.id == 'iq1'
        assert inline_query.from_user.id == 42
        assert inline_query.from_user.username == 'ada'
        assert inline_query.query == 'varna'
        assert inline_query.offset == ''
        assert inline_query.chat_type == 'private'
        assert inline_query.location == {'latitude': 1.0, 'longitude': 2.0}

    def test_parses_minimal_inline_query(self):
        inline_query = VarnaInlineQuery(
            {
                'id': 'iq2',
                'from': {'id': 1, 'first_name': 'X'},
                'query': '',
                'offset': '',
            }
        )

        assert inline_query.chat_type is None
        assert inline_query.location is None

    def test_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaInlineQuery(
                {
                    'from': {'id': 1, 'first_name': 'X'},
                    'query': '',
                    'offset': '',
                }
            )

    def test_from_user_is_required(self):
        with pytest.raises(KeyError):
            VarnaInlineQuery({'id': 'iq', 'query': '', 'offset': ''})

    def test_query_is_required(self):
        with pytest.raises(KeyError):
            VarnaInlineQuery(
                {
                    'id': 'iq',
                    'from': {'id': 1, 'first_name': 'X'},
                    'offset': '',
                }
            )

    def test_offset_is_required(self):
        with pytest.raises(KeyError):
            VarnaInlineQuery(
                {
                    'id': 'iq',
                    'from': {'id': 1, 'first_name': 'X'},
                    'query': '',
                }
            )

    def test_answer_calls_bot(self):
        async def run():
            calls = []

            class FakeBot:
                async def answer_inline_query(self, **kwargs):
                    calls.append(kwargs)
                    return True

            inline_query = VarnaInlineQuery(
                FULL_INLINE_JSON,
                bot=FakeBot(),
            )
            results = [
                InlineQueryResultArticle(
                    '1',
                    'Title',
                    {'message_text': 'hi'},
                )
            ]
            button = InlineQueryResultsButton('Go', start_parameter='s')

            result = await inline_query.answer(
                results,
                cache_time=10,
                is_personal=True,
                next_offset='2',
                button=button,
            )

            assert result is True
            assert calls == [
                {
                    'inline_query_id': 'iq1',
                    'results': results,
                    'cache_time': 10,
                    'is_personal': True,
                    'next_offset': '2',
                    'button': button,
                }
            ]

        asyncio.run(run())

    def test_answer_without_bot_raises(self):
        async def run():
            inline_query = VarnaInlineQuery(FULL_INLINE_JSON)

            with pytest.raises(RuntimeError, match='no bot'):
                await inline_query.answer([])

        asyncio.run(run())


class TestVarnaUpdateInline:
    def test_parses_inline_query(self):
        update = VarnaUpdate(
            {'update_id': 9, 'inline_query': FULL_INLINE_JSON}
        )

        assert update.inline_query is not None
        assert update.inline_query.id == 'iq1'
        assert update.inline_query.from_user.id == 42

    def test_no_inline_query(self):
        update = VarnaUpdate({'update_id': 10})
        assert update.inline_query is None


class TestInlineQueryResultsButton:
    def test_to_dict_with_start_parameter(self):
        button = InlineQueryResultsButton('Go', start_parameter='s')

        assert button.to_dict() == {'text': 'Go', 'start_parameter': 's'}

    def test_to_dict_with_web_app(self):
        button = InlineQueryResultsButton('Open', web_app={'url': 'https://x'})

        assert button.to_dict() == {
            'text': 'Open',
            'web_app': {'url': 'https://x'},
        }

    def test_empty_text_raises(self):
        with pytest.raises(ValueError, match='must not be empty'):
            InlineQueryResultsButton('')


ALL_RESULT_CASES = [
    (
        InlineQueryResultCachedAudio,
        {'id': '1', 'audio_file_id': 'a'},
        'audio',
        {'audio_file_id'},
    ),
    (
        InlineQueryResultCachedDocument,
        {'id': '1', 'title': 't', 'document_file_id': 'd'},
        'document',
        {'title', 'document_file_id'},
    ),
    (
        InlineQueryResultCachedGif,
        {'id': '1', 'gif_file_id': 'g'},
        'gif',
        {'gif_file_id'},
    ),
    (
        InlineQueryResultCachedMpeg4Gif,
        {'id': '1', 'mpeg4_file_id': 'm'},
        'mpeg4_gif',
        {'mpeg4_file_id'},
    ),
    (
        InlineQueryResultCachedPhoto,
        {'id': '1', 'photo_file_id': 'p'},
        'photo',
        {'photo_file_id'},
    ),
    (
        InlineQueryResultCachedSticker,
        {'id': '1', 'sticker_file_id': 's'},
        'sticker',
        {'sticker_file_id'},
    ),
    (
        InlineQueryResultCachedVideo,
        {'id': '1', 'video_file_id': 'v', 'title': 't'},
        'video',
        {'video_file_id', 'title'},
    ),
    (
        InlineQueryResultCachedVoice,
        {'id': '1', 'voice_file_id': 'v', 'title': 't'},
        'voice',
        {'voice_file_id', 'title'},
    ),
    (
        InlineQueryResultArticle,
        {
            'id': '1',
            'title': 't',
            'input_message_content': {'message_text': 'hi'},
        },
        'article',
        {'title', 'input_message_content'},
    ),
    (
        InlineQueryResultAudio,
        {'id': '1', 'audio_url': 'u', 'title': 't'},
        'audio',
        {'audio_url', 'title'},
    ),
    (
        InlineQueryResultContact,
        {'id': '1', 'phone_number': '+1', 'first_name': 'A'},
        'contact',
        {'phone_number', 'first_name'},
    ),
    (
        InlineQueryResultGame,
        {'id': '1', 'game_short_name': 'g'},
        'game',
        {'game_short_name'},
    ),
    (
        InlineQueryResultDocument,
        {
            'id': '1',
            'title': 't',
            'document_url': 'u',
            'mime_type': 'application/pdf',
        },
        'document',
        {'title', 'document_url', 'mime_type'},
    ),
    (
        InlineQueryResultGif,
        {'id': '1', 'gif_url': 'u', 'thumbnail_url': 't'},
        'gif',
        {'gif_url', 'thumbnail_url'},
    ),
    (
        InlineQueryResultLocation,
        {'id': '1', 'latitude': 1.0, 'longitude': 2.0, 'title': 't'},
        'location',
        {'latitude', 'longitude', 'title'},
    ),
    (
        InlineQueryResultMpeg4Gif,
        {'id': '1', 'mpeg4_url': 'u', 'thumbnail_url': 't'},
        'mpeg4_gif',
        {'mpeg4_url', 'thumbnail_url'},
    ),
    (
        InlineQueryResultPhoto,
        {'id': '1', 'photo_url': 'u', 'thumbnail_url': 't'},
        'photo',
        {'photo_url', 'thumbnail_url'},
    ),
    (
        InlineQueryResultVenue,
        {
            'id': '1',
            'latitude': 1.0,
            'longitude': 2.0,
            'title': 't',
            'address': 'a',
        },
        'venue',
        {'latitude', 'longitude', 'title', 'address'},
    ),
    (
        InlineQueryResultVideo,
        {
            'id': '1',
            'video_url': 'u',
            'mime_type': 'video/mp4',
            'thumbnail_url': 't',
            'title': 'T',
        },
        'video',
        {'video_url', 'mime_type', 'thumbnail_url', 'title'},
    ),
    (
        InlineQueryResultVoice,
        {'id': '1', 'voice_url': 'u', 'title': 't'},
        'voice',
        {'voice_url', 'title'},
    ),
]


class TestInlineQueryResults:
    @pytest.mark.parametrize(
        'cls,kwargs,expected_type,required_keys',
        ALL_RESULT_CASES,
    )
    def test_serializes_required_fields(
        self, cls, kwargs, expected_type, required_keys
    ):
        result = cls(**kwargs)

        assert isinstance(result, InlineQueryResult)
        assert result.to_dict()['type'] == expected_type
        assert result.to_dict()['id'] == '1'
        for key in required_keys:
            assert result.to_dict()[key] == kwargs[key]

    def test_omits_none_optional_fields(self):
        result = InlineQueryResultArticle(
            '1',
            'Title',
            {'message_text': 'hi'},
        )

        assert result.to_dict() == {
            'type': 'article',
            'id': '1',
            'title': 'Title',
            'input_message_content': {'message_text': 'hi'},
        }

    def test_empty_id_raises(self):
        with pytest.raises(ValueError, match='must not be empty'):
            InlineQueryResultArticle('', 'Title', {'message_text': 'hi'})

    def test_serializes_nested_objects(self):
        class Markup:
            def to_dict(self):
                return {'inline_keyboard': []}

        result = InlineQueryResultArticle(
            '1',
            'Title',
            {'message_text': 'hi'},
            reply_markup=Markup(),
        )

        assert result.to_dict()['reply_markup'] == {'inline_keyboard': []}


class TestClientAnswerInlineQuery:
    def test_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            results = [
                InlineQueryResultArticle(
                    '1',
                    'Title',
                    {'message_text': 'hi'},
                )
            ]
            button = InlineQueryResultsButton('Go', start_parameter='s')

            result = await client.answer_inline_query(
                'iq1',
                results,
                cache_time=5,
                next_offset='2',
                button=button,
            )

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'inline_query_id': 'iq1',
                'results': results,
                'cache_time': 5,
                'is_personal': None,
                'next_offset': '2',
                'button': button,
            }

        asyncio.run(run())


class TestBotInlineDispatch:
    def test_registers_inline_query_listener(self):
        class Listener:
            def __init__(self, varna):
                self.varna = varna

            @EventHandler(EventType.INLINE_QUERY)
            async def on_inline_query(self, inline_query):
                pass

        bot = VarnaBot(token='TOKEN')
        bot.add_listener(Listener)

        assert any(
            'on_inline_query' in key
            for key in bot.event_listener.listeners[EventType.INLINE_QUERY]
        )

    def test_dispatches_inline_query(self):
        async def run():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.INLINE_QUERY)
                async def on_inline_query(self, inline_query):
                    received.append(inline_query.query)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_update(
                {'update_id': 3, 'inline_query': FULL_INLINE_JSON}
            )

            assert received == ['varna']

        asyncio.run(run())
