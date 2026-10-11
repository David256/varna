"""Tests for sticker upload, parsing, metadata and download (offline)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from varna.client import VarnaClient
from varna.input_file import InputFile
from varna.models import VarnaFile, VarnaMaskPosition, VarnaMessage, VarnaSticker


STICKER_JSON = {
    'file_id': 'sticker-id',
    'file_unique_id': 'sticker-unique',
    'type': 'regular',
    'width': 512,
    'height': 512,
    'is_animated': False,
    'is_video': False,
    'emoji': '👍',
    'set_name': 'thumbsup',
    'file_size': 12345,
    'thumbnail': {
        'file_id': 'thumb-id',
        'file_unique_id': 'thumb-unique',
        'width': 128,
        'height': 128,
    },
    'mask_position': {
        'point': 'eyes',
        'x_shift': -0.5,
        'y_shift': 0.25,
        'scale': 1.5,
    },
}


def sticker_message(bot=None, **extra):
    data = {
        'message_id': 83,
        'date': 1600000000,
        'chat': {'id': 16, 'type': 'private'},
        'sticker': STICKER_JSON,
    }
    data.update(extra)
    return VarnaMessage(data, bot=bot)


class TestVarnaSticker:
    def test_parses_full_sticker(self):
        sticker = VarnaSticker(STICKER_JSON)

        assert sticker.file_id == 'sticker-id'
        assert sticker.file_unique_id == 'sticker-unique'
        assert sticker.type == 'regular'
        assert sticker.width == 512
        assert sticker.height == 512
        assert sticker.is_animated is False
        assert sticker.is_video is False
        assert sticker.emoji == '👍'
        assert sticker.set_name == 'thumbsup'
        assert sticker.file_size == 12345
        assert sticker.thumbnail.file_id == 'thumb-id'
        assert isinstance(sticker.mask_position, VarnaMaskPosition)
        assert sticker.mask_position.point == 'eyes'
        assert sticker.mask_position.x_shift == -0.5
        assert sticker.mask_position.y_shift == 0.25
        assert sticker.mask_position.scale == 1.5

    def test_parses_minimal_sticker(self):
        sticker = VarnaSticker(
            {
                'file_id': 'sticker-id',
                'file_unique_id': 'sticker-unique',
                'type': 'mask',
                'width': 64,
                'height': 64,
                'is_animated': False,
                'is_video': False,
            }
        )

        assert sticker.emoji is None
        assert sticker.set_name is None
        assert sticker.file_size is None
        assert sticker.thumbnail is None
        assert sticker.premium_animation is None
        assert sticker.mask_position is None
        assert sticker.custom_emoji_id is None
        assert sticker.needs_repainting is None

    def test_file_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaSticker(
                {
                    'file_unique_id': 'u',
                    'type': 'regular',
                    'width': 1,
                    'height': 1,
                    'is_animated': False,
                    'is_video': False,
                }
            )

    def test_type_is_required(self):
        with pytest.raises(KeyError):
            VarnaSticker(
                {
                    'file_id': 'a',
                    'file_unique_id': 'u',
                    'width': 1,
                    'height': 1,
                    'is_animated': False,
                    'is_video': False,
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
                            'file_path': 'stickers/file.webp',
                        },
                        bot=self,
                    )

            bot = FakeBot()
            sticker = VarnaSticker(STICKER_JSON, bot=bot)

            file = await sticker.get_file()

            assert isinstance(file, VarnaFile)
            assert file.file_id == 'sticker-id'
            assert file.file_path == 'stickers/file.webp'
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
                            'file_path': 'stickers/file.webp',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    return b'WEBPDATA'

            sticker = VarnaSticker(STICKER_JSON, bot=FakeBot())

            assert await sticker.download() == b'WEBPDATA'

        asyncio.run(run())

    def test_get_file_without_bot_raises(self):
        async def run():
            sticker = VarnaSticker(STICKER_JSON)

            with pytest.raises(RuntimeError, match='no bot'):
                await sticker.get_file()

        asyncio.run(run())


class TestVarnaMessageSticker:
    def test_identifies_sticker_message(self):
        message = sticker_message()

        assert message.is_sticker is True
        assert isinstance(message.sticker, VarnaSticker)
        assert message.sticker.emoji == '👍'

    def test_sticker_is_none_for_text_message(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hello',
            }
        )

        assert message.is_sticker is False
        assert message.sticker is None

    def test_send_sticker_returns_message(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_sticker(self, chat, sticker, **kwargs):
                    calls.append((chat, sticker, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 16, 'type': 'private'},
                            'sticker': STICKER_JSON,
                        },
                        bot=self,
                    )

            bot = FakeBot()
            message = sticker_message(bot)

            result = await message.send_sticker('file-id', emoji='👍')

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 99
            assert result.bot is bot
            assert calls == [
                (message.chat, 'file-id', {'emoji': '👍'})
            ]

        asyncio.run(run())

    def test_reply_sticker_uses_reply_parameters(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_sticker(self, chat, sticker, **kwargs):
                    calls.append((chat, sticker, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 16, 'type': 'private'},
                            'sticker': STICKER_JSON,
                        },
                        bot=self,
                    )

            message = sticker_message(FakeBot())

            await message.reply_sticker('file-id')

            assert calls == [
                (
                    message.chat,
                    'file-id',
                    {'reply_parameters': {'message_id': 83}},
                )
            ]

        asyncio.run(run())

    def test_send_sticker_without_bot_raises(self):
        async def run():
            message = sticker_message()

            with pytest.raises(RuntimeError, match='no bot'):
                await message.send_sticker('file-id')

        asyncio.run(run())

    def test_download_sticker_returns_bytes(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    assert file_id == 'sticker-id'
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'stickers/file.webp',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    return b'WEBPDATA'

            message = sticker_message(FakeBot())

            assert await message.download_sticker() == b'WEBPDATA'

        asyncio.run(run())

    def test_download_sticker_without_sticker_raises(self):
        async def run():
            message = VarnaMessage(
                {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hello',
                }
            )

            with pytest.raises(TypeError, match='no sticker'):
                await message.download_sticker()

        asyncio.run(run())


class TestClientSendSticker:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_send_sticker_by_file_id_uses_json(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 1}}')
            )

            result = await client.send_sticker(10, 'file-id', emoji='👍')

            assert result == {'message_id': 1}

            url, body, timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/sendSticker'
            assert client._post.call_args.kwargs == {}
            assert json.loads(body.decode('utf-8')) == {
                'chat_id': 10,
                'sticker': 'file-id',
                'emoji': '👍',
            }

        asyncio.run(run())

    def test_send_sticker_uploads_input_file_as_multipart(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 2}}')
            )

            sticker = InputFile(b'WEBPDATA', filename='sticker.webp')
            await client.send_sticker(10, sticker, emoji='🎉')

            url, body, timeout = client._post.call_args[0]
            kwargs = client._post.call_args.kwargs

            assert url == 'https://api.telegram.org/botTOKEN/sendSticker'
            assert 'multipart/form-data; boundary=' in kwargs['content_type']
            assert b'WEBPDATA' in body
            assert b'name="sticker"; filename="sticker.webp"' in body
            assert b'Content-Type: image/webp' in body

        asyncio.run(run())

    def test_send_sticker_forwards_all_options(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 3}}
            )

            await client.send_sticker(
                10,
                'file-id',
                business_connection_id='b1',
                message_thread_id=5,
                direct_messages_topic_id=6,
                receiver_user_id=7,
                callback_query_id='cb1',
                emoji='🎉',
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
                'sticker': 'file-id',
                'business_connection_id': 'b1',
                'message_thread_id': 5,
                'direct_messages_topic_id': 6,
                'receiver_user_id': 7,
                'callback_query_id': 'cb1',
                'emoji': '🎉',
                'disable_notification': True,
                'protect_content': True,
                'allow_paid_broadcast': False,
                'message_effect_id': 'effect',
                'suggested_post_parameters': {'x': 1},
                'reply_parameters': {'message_id': 9},
                'reply_markup': {'inline_keyboard': []},
            }

        asyncio.run(run())
