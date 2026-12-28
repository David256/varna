"""Tests for animation (GIF) upload, parsing, metadata and download (offline)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from varna.client import VarnaClient
from varna.input_file import InputFile
from varna.models import (
    VarnaAnimation,
    VarnaFile,
    VarnaMessage,
    VarnaPhotoSize,
)

ANIMATION_JSON = {
    'file_id': 'animation-id',
    'file_unique_id': 'animation-unique',
    'width': 640,
    'height': 360,
    'duration': 3,
    'thumbnail': {
        'file_id': 'thumb-id',
        'file_unique_id': 'thumb-unique',
        'width': 320,
        'height': 180,
    },
    'file_name': 'cat.gif',
    'mime_type': 'video/mp4',
    'file_size': 98765,
}


def animation_message(bot=None, **extra):
    data = {
        'message_id': 82,
        'date': 1600000000,
        'chat': {'id': 15, 'type': 'private'},
        'animation': ANIMATION_JSON,
        'caption': 'the animation',
    }
    data.update(extra)
    return VarnaMessage(data, bot=bot)


class TestVarnaAnimation:
    def test_parses_full_animation(self):
        animation = VarnaAnimation(ANIMATION_JSON)

        assert animation.file_id == 'animation-id'
        assert animation.file_unique_id == 'animation-unique'
        assert animation.width == 640
        assert animation.height == 360
        assert animation.duration == 3
        assert animation.file_name == 'cat.gif'
        assert animation.mime_type == 'video/mp4'
        assert animation.file_size == 98765

        assert isinstance(animation.thumbnail, VarnaPhotoSize)
        assert animation.thumbnail.file_id == 'thumb-id'

    def test_parses_minimal_animation(self):
        animation = VarnaAnimation(
            {
                'file_id': 'animation-id',
                'file_unique_id': 'animation-unique',
                'width': 100,
                'height': 100,
                'duration': 1,
            }
        )

        assert animation.thumbnail is None
        assert animation.file_name is None
        assert animation.mime_type is None
        assert animation.file_size is None

    def test_file_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaAnimation(
                {
                    'file_unique_id': 'u',
                    'width': 1,
                    'height': 1,
                    'duration': 1,
                }
            )

    def test_duration_is_required(self):
        with pytest.raises(KeyError):
            VarnaAnimation(
                {
                    'file_id': 'a',
                    'file_unique_id': 'u',
                    'width': 1,
                    'height': 1,
                }
            )

    def test_get_file_returns_varna_file(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'animations/cat.gif',
                        },
                        bot=self,
                    )

            bot = FakeBot()
            animation = VarnaAnimation(ANIMATION_JSON, bot=bot)

            file = await animation.get_file()

            assert isinstance(file, VarnaFile)
            assert file.file_id == 'animation-id'
            assert file.file_path == 'animations/cat.gif'
            assert file.bot is bot

        asyncio.run(run())

    def test_download_returns_bytes(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'animations/cat.gif',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    return b'GIFDATA'

            animation = VarnaAnimation(ANIMATION_JSON, bot=FakeBot())

            assert await animation.download() == b'GIFDATA'

        asyncio.run(run())

    def test_get_file_without_bot_raises(self):
        async def run():
            animation = VarnaAnimation(ANIMATION_JSON)

            with pytest.raises(RuntimeError, match='no bot'):
                await animation.get_file()

        asyncio.run(run())


class TestVarnaMessageAnimation:
    def test_identifies_animation_message(self):
        message = animation_message()

        assert message.is_animation is True
        assert isinstance(message.animation, VarnaAnimation)
        assert message.animation.duration == 3
        assert message.caption == 'the animation'

    def test_animation_is_none_for_text_message(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hello',
            }
        )

        assert message.is_animation is False
        assert message.animation is None

    def test_send_animation_returns_message(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_animation(self, chat, animation, **kwargs):
                    calls.append((chat, animation, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 15, 'type': 'private'},
                            'animation': ANIMATION_JSON,
                        },
                        bot=self,
                    )

            bot = FakeBot()
            message = animation_message(bot)

            result = await message.send_animation('file-id', caption='here')

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 99
            assert result.bot is bot
            assert calls == [(message.chat, 'file-id', {'caption': 'here'})]

        asyncio.run(run())

    def test_reply_animation_uses_reply_parameters(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_animation(self, chat, animation, **kwargs):
                    calls.append((chat, animation, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 15, 'type': 'private'},
                            'animation': ANIMATION_JSON,
                        },
                        bot=self,
                    )

            message = animation_message(FakeBot())

            await message.reply_animation('file-id')

            assert calls == [
                (
                    message.chat,
                    'file-id',
                    {'reply_parameters': {'message_id': 82}},
                )
            ]

        asyncio.run(run())

    def test_send_animation_without_bot_raises(self):
        async def run():
            message = animation_message()

            with pytest.raises(RuntimeError, match='no bot'):
                await message.send_animation('file-id')

        asyncio.run(run())

    def test_download_animation_returns_bytes(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    assert file_id == 'animation-id'
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'animations/cat.gif',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    return b'GIFDATA'

            message = animation_message(FakeBot())

            assert await message.download_animation() == b'GIFDATA'

        asyncio.run(run())

    def test_download_animation_without_animation_raises(self):
        async def run():
            message = VarnaMessage(
                {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hello',
                }
            )

            with pytest.raises(TypeError, match='no animation'):
                await message.download_animation()

        asyncio.run(run())


class TestClientSendAnimation:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_send_animation_by_file_id_uses_json(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 1}}')
            )

            result = await client.send_animation(
                10, 'file-id', caption='hello'
            )

            assert result == {'message_id': 1}

            url, body, _timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/sendAnimation'
            assert client._post.call_args.kwargs == {}
            assert json.loads(body.decode('utf-8')) == {
                'chat_id': 10,
                'animation': 'file-id',
                'caption': 'hello',
            }

        asyncio.run(run())

    def test_send_animation_uploads_input_file_as_multipart(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 2}}')
            )

            animation = InputFile(b'GIFDATA', filename='cat.gif')
            await client.send_animation(10, animation, caption='uploaded')

            url, body, _timeout = client._post.call_args[0]
            kwargs = client._post.call_args.kwargs

            assert url == 'https://api.telegram.org/botTOKEN/sendAnimation'
            assert 'multipart/form-data; boundary=' in kwargs['content_type']
            assert b'GIFDATA' in body
            assert b'name="animation"; filename="cat.gif"' in body
            assert b'Content-Type: image/gif' in body

        asyncio.run(run())

    def test_send_animation_uploads_thumbnail(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 3}}')
            )

            animation = InputFile(b'GIFDATA', filename='cat.gif')
            thumbnail = InputFile(b'THUMBDATA', filename='thumb.jpg')

            await client.send_animation(
                10,
                animation,
                thumbnail=thumbnail,
            )

            body = client._post.call_args[0][1]

            assert b'name="animation"; filename="cat.gif"' in body
            assert b'name="thumbnail"; filename="thumb.jpg"' in body
            assert b'THUMBDATA' in body

        asyncio.run(run())

    def test_send_animation_forwards_all_options(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 3}}
            )

            await client.send_animation(
                10,
                'file-id',
                business_connection_id='b1',
                message_thread_id=5,
                direct_messages_topic_id=6,
                receiver_user_id=7,
                callback_query_id='cb1',
                duration=3,
                width=640,
                height=360,
                thumbnail='thumb-id',
                caption='cap',
                parse_mode='HTML',
                caption_entities=[{'type': 'bold', 'offset': 0, 'length': 3}],
                show_caption_above_media=True,
                has_spoiler=True,
                disable_notification=True,
                protect_content=True,
                allow_paid_broadcast=False,
                message_effect_id='effect',
                suggested_post_parameters={'x': 1},
                reply_parameters={'message_id': 9},
                reply_markup={'inline_keyboard': []},
            )

            kwargs = client.api_request.call_args.kwargs
            assert kwargs == {
                'chat_id': 10,
                'animation': 'file-id',
                'business_connection_id': 'b1',
                'message_thread_id': 5,
                'direct_messages_topic_id': 6,
                'receiver_user_id': 7,
                'callback_query_id': 'cb1',
                'duration': 3,
                'width': 640,
                'height': 360,
                'thumbnail': 'thumb-id',
                'caption': 'cap',
                'parse_mode': 'HTML',
                'caption_entities': [
                    {'type': 'bold', 'offset': 0, 'length': 3}
                ],
                'show_caption_above_media': True,
                'has_spoiler': True,
                'disable_notification': True,
                'protect_content': True,
                'allow_paid_broadcast': False,
                'message_effect_id': 'effect',
                'suggested_post_parameters': {'x': 1},
                'reply_parameters': {'message_id': 9},
                'reply_markup': {'inline_keyboard': []},
            }

        asyncio.run(run())
