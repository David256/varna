"""Tests for voice note upload, parsing, metadata and download (offline)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from varna.client import VarnaClient
from varna.input_file import InputFile
from varna.models import VarnaFile, VarnaMessage, VarnaVoice


VOICE_JSON = {
    'file_id': 'voice-id',
    'file_unique_id': 'voice-unique',
    'duration': 12,
    'mime_type': 'audio/ogg',
    'file_size': 9876,
}


def voice_message(bot=None, **extra):
    data = {
        'message_id': 81,
        'date': 1600000000,
        'chat': {'id': 14, 'type': 'private'},
        'voice': VOICE_JSON,
        'caption': 'the voice note',
    }
    data.update(extra)
    return VarnaMessage(data, bot=bot)


class TestVarnaVoice:
    def test_parses_full_voice(self):
        voice = VarnaVoice(VOICE_JSON)

        assert voice.file_id == 'voice-id'
        assert voice.file_unique_id == 'voice-unique'
        assert voice.duration == 12
        assert voice.mime_type == 'audio/ogg'
        assert voice.file_size == 9876

    def test_parses_minimal_voice(self):
        voice = VarnaVoice(
            {
                'file_id': 'voice-id',
                'file_unique_id': 'voice-unique',
                'duration': 1,
            }
        )

        assert voice.mime_type is None
        assert voice.file_size is None

    def test_file_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaVoice({'file_unique_id': 'u', 'duration': 1})

    def test_duration_is_required(self):
        with pytest.raises(KeyError):
            VarnaVoice({'file_id': 'a', 'file_unique_id': 'u'})

    def test_get_file_returns_varna_file(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'voice/note.ogg',
                        },
                        bot=self,
                    )

            bot = FakeBot()
            voice = VarnaVoice(VOICE_JSON, bot=bot)

            file = await voice.get_file()

            assert isinstance(file, VarnaFile)
            assert file.file_id == 'voice-id'
            assert file.file_path == 'voice/note.ogg'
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
                            'file_path': 'voice/note.ogg',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    return b'OGGDATA'

            voice = VarnaVoice(VOICE_JSON, bot=FakeBot())

            assert await voice.download() == b'OGGDATA'

        asyncio.run(run())

    def test_get_file_without_bot_raises(self):
        async def run():
            voice = VarnaVoice(VOICE_JSON)

            with pytest.raises(RuntimeError, match='no bot'):
                await voice.get_file()

        asyncio.run(run())


class TestVarnaMessageVoice:
    def test_identifies_voice_message(self):
        message = voice_message()

        assert message.is_voice is True
        assert isinstance(message.voice, VarnaVoice)
        assert message.voice.duration == 12
        assert message.caption == 'the voice note'

    def test_voice_is_none_for_text_message(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hello',
            }
        )

        assert message.is_voice is False
        assert message.voice is None

    def test_send_voice_returns_message(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_voice(self, chat, voice, **kwargs):
                    calls.append((chat, voice, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 14, 'type': 'private'},
                            'voice': VOICE_JSON,
                        },
                        bot=self,
                    )

            bot = FakeBot()
            message = voice_message(bot)

            result = await message.send_voice('file-id', caption='here')

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 99
            assert result.bot is bot
            assert calls == [
                (message.chat, 'file-id', {'caption': 'here'})
            ]

        asyncio.run(run())

    def test_reply_voice_uses_reply_parameters(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_voice(self, chat, voice, **kwargs):
                    calls.append((chat, voice, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 14, 'type': 'private'},
                            'voice': VOICE_JSON,
                        },
                        bot=self,
                    )

            message = voice_message(FakeBot())

            await message.reply_voice('file-id')

            assert calls == [
                (
                    message.chat,
                    'file-id',
                    {'reply_parameters': {'message_id': 81}},
                )
            ]

        asyncio.run(run())

    def test_send_voice_without_bot_raises(self):
        async def run():
            message = voice_message()

            with pytest.raises(RuntimeError, match='no bot'):
                await message.send_voice('file-id')

        asyncio.run(run())

    def test_download_voice_returns_bytes(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    assert file_id == 'voice-id'
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'voice/note.ogg',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    return b'OGGDATA'

            message = voice_message(FakeBot())

            assert await message.download_voice() == b'OGGDATA'

        asyncio.run(run())

    def test_download_voice_without_voice_raises(self):
        async def run():
            message = VarnaMessage(
                {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hello',
                }
            )

            with pytest.raises(TypeError, match='no voice'):
                await message.download_voice()

        asyncio.run(run())


class TestClientSendVoice:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_send_voice_by_file_id_uses_json(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 1}}')
            )

            result = await client.send_voice(10, 'file-id', caption='hello')

            assert result == {'message_id': 1}

            url, body, timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/sendVoice'
            assert client._post.call_args.kwargs == {}
            assert json.loads(body.decode('utf-8')) == {
                'chat_id': 10,
                'voice': 'file-id',
                'caption': 'hello',
            }

        asyncio.run(run())

    def test_send_voice_uploads_input_file_as_multipart(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 2}}')
            )

            voice = InputFile(b'OGGDATA', filename='note.ogg')
            await client.send_voice(10, voice, caption='uploaded')

            url, body, timeout = client._post.call_args[0]
            kwargs = client._post.call_args.kwargs

            assert url == 'https://api.telegram.org/botTOKEN/sendVoice'
            assert 'multipart/form-data; boundary=' in kwargs['content_type']
            assert b'OGGDATA' in body
            assert b'name="voice"; filename="note.ogg"' in body
            assert b'Content-Type: audio/ogg' in body

        asyncio.run(run())

    def test_send_voice_forwards_all_options(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 3}}
            )

            await client.send_voice(
                10,
                'file-id',
                business_connection_id='b1',
                message_thread_id=5,
                direct_messages_topic_id=6,
                receiver_user_id=7,
                callback_query_id='cb1',
                caption='cap',
                parse_mode='HTML',
                caption_entities=[{'type': 'bold', 'offset': 0, 'length': 3}],
                duration=12,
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
                'voice': 'file-id',
                'business_connection_id': 'b1',
                'message_thread_id': 5,
                'direct_messages_topic_id': 6,
                'receiver_user_id': 7,
                'callback_query_id': 'cb1',
                'caption': 'cap',
                'parse_mode': 'HTML',
                'caption_entities': [
                    {'type': 'bold', 'offset': 0, 'length': 3}
                ],
                'duration': 12,
                'disable_notification': True,
                'protect_content': True,
                'allow_paid_broadcast': False,
                'message_effect_id': 'effect',
                'suggested_post_parameters': {'x': 1},
                'reply_parameters': {'message_id': 9},
                'reply_markup': {'inline_keyboard': []},
            }

        asyncio.run(run())
