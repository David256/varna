"""Tests for audio upload, parsing, metadata and download (offline)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from varna.client import VarnaClient
from varna.input_file import InputFile
from varna.models import VarnaAudio, VarnaFile, VarnaMessage, VarnaPhotoSize


AUDIO_JSON = {
    'file_id': 'audio-id',
    'file_unique_id': 'audio-unique',
    'duration': 180,
    'performer': 'Artist',
    'title': 'Song',
    'file_name': 'song.mp3',
    'mime_type': 'audio/mpeg',
    'file_size': 4096,
    'thumbnail': {
        'file_id': 'thumb-id',
        'file_unique_id': 'thumb-unique',
        'width': 300,
        'height': 300,
    },
}


def audio_message(bot=None, **extra):
    data = {
        'message_id': 79,
        'date': 1600000000,
        'chat': {'id': 12, 'type': 'private'},
        'audio': AUDIO_JSON,
        'caption': 'the song',
    }
    data.update(extra)
    return VarnaMessage(data, bot=bot)


class TestVarnaAudio:
    def test_parses_full_audio(self):
        audio = VarnaAudio(AUDIO_JSON)

        assert audio.file_id == 'audio-id'
        assert audio.file_unique_id == 'audio-unique'
        assert audio.duration == 180
        assert audio.performer == 'Artist'
        assert audio.title == 'Song'
        assert audio.file_name == 'song.mp3'
        assert audio.mime_type == 'audio/mpeg'
        assert audio.file_size == 4096

        assert isinstance(audio.thumbnail, VarnaPhotoSize)
        assert audio.thumbnail.file_id == 'thumb-id'

    def test_parses_minimal_audio(self):
        audio = VarnaAudio(
            {
                'file_id': 'audio-id',
                'file_unique_id': 'audio-unique',
                'duration': 10,
            }
        )

        assert audio.performer is None
        assert audio.title is None
        assert audio.file_name is None
        assert audio.mime_type is None
        assert audio.file_size is None
        assert audio.thumbnail is None

    def test_file_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaAudio({'file_unique_id': 'u', 'duration': 10})

    def test_duration_is_required(self):
        with pytest.raises(KeyError):
            VarnaAudio({'file_id': 'a', 'file_unique_id': 'u'})

    def test_get_file_returns_varna_file(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'music/song.mp3',
                        },
                        bot=self,
                    )

            bot = FakeBot()
            audio = VarnaAudio(AUDIO_JSON, bot=bot)

            file = await audio.get_file()

            assert isinstance(file, VarnaFile)
            assert file.file_id == 'audio-id'
            assert file.file_path == 'music/song.mp3'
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
                            'file_path': 'music/song.mp3',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    return b'MP3DATA'

            audio = VarnaAudio(AUDIO_JSON, bot=FakeBot())

            assert await audio.download() == b'MP3DATA'

        asyncio.run(run())

    def test_get_file_without_bot_raises(self):
        async def run():
            audio = VarnaAudio(AUDIO_JSON)

            with pytest.raises(RuntimeError, match='no bot'):
                await audio.get_file()

        asyncio.run(run())


class TestVarnaMessageAudio:
    def test_identifies_audio_message(self):
        message = audio_message()

        assert message.is_audio is True
        assert isinstance(message.audio, VarnaAudio)
        assert message.audio.title == 'Song'
        assert message.caption == 'the song'

    def test_audio_is_none_for_text_message(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hello',
            }
        )

        assert message.is_audio is False
        assert message.audio is None

    def test_send_audio_returns_message(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_audio(self, chat, audio, **kwargs):
                    calls.append((chat, audio, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 12, 'type': 'private'},
                            'audio': AUDIO_JSON,
                        },
                        bot=self,
                    )

            bot = FakeBot()
            message = audio_message(bot)

            result = await message.send_audio('file-id', title='Song')

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 99
            assert result.bot is bot
            assert calls == [
                (message.chat, 'file-id', {'title': 'Song'})
            ]

        asyncio.run(run())

    def test_reply_audio_uses_reply_parameters(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_audio(self, chat, audio, **kwargs):
                    calls.append((chat, audio, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 12, 'type': 'private'},
                            'audio': AUDIO_JSON,
                        },
                        bot=self,
                    )

            message = audio_message(FakeBot())

            await message.reply_audio('file-id')

            assert calls == [
                (
                    message.chat,
                    'file-id',
                    {'reply_parameters': {'message_id': 79}},
                )
            ]

        asyncio.run(run())

    def test_send_audio_without_bot_raises(self):
        async def run():
            message = audio_message()

            with pytest.raises(RuntimeError, match='no bot'):
                await message.send_audio('file-id')

        asyncio.run(run())

    def test_download_audio_returns_bytes(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    assert file_id == 'audio-id'
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'music/song.mp3',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    return b'MP3DATA'

            message = audio_message(FakeBot())

            assert await message.download_audio() == b'MP3DATA'

        asyncio.run(run())

    def test_download_audio_without_audio_raises(self):
        async def run():
            message = VarnaMessage(
                {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hello',
                }
            )

            with pytest.raises(TypeError, match='no audio'):
                await message.download_audio()

        asyncio.run(run())


class TestClientSendAudio:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_send_audio_by_file_id_uses_json(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 1}}')
            )

            result = await client.send_audio(10, 'file-id', title='Song')

            assert result == {'message_id': 1}

            url, body, timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/sendAudio'
            assert client._post.call_args.kwargs == {}
            assert json.loads(body.decode('utf-8')) == {
                'chat_id': 10,
                'audio': 'file-id',
                'title': 'Song',
            }

        asyncio.run(run())

    def test_send_audio_uploads_input_file_as_multipart(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 2}}')
            )

            audio = InputFile(b'MP3DATA', filename='song.mp3')
            await client.send_audio(10, audio, caption='uploaded')

            url, body, timeout = client._post.call_args[0]
            kwargs = client._post.call_args.kwargs

            assert url == 'https://api.telegram.org/botTOKEN/sendAudio'
            assert 'multipart/form-data; boundary=' in kwargs['content_type']
            assert b'MP3DATA' in body
            assert b'name="audio"; filename="song.mp3"' in body
            assert b'Content-Type: audio/mpeg' in body

        asyncio.run(run())

    def test_send_audio_uploads_thumbnail_input_file(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 3}}')
            )

            audio = InputFile(b'MP3DATA', filename='song.mp3')
            thumbnail = InputFile(b'JPEGDATA', filename='cover.jpg')

            await client.send_audio(10, audio, thumbnail=thumbnail)

            body = client._post.call_args[0][1]

            assert b'name="audio"; filename="song.mp3"' in body
            assert b'name="thumbnail"; filename="cover.jpg"' in body
            assert b'JPEGDATA' in body

        asyncio.run(run())

    def test_send_audio_forwards_all_options(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 3}}
            )

            await client.send_audio(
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
                duration=180,
                performer='Artist',
                title='Song',
                thumbnail='thumb-id',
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
                'audio': 'file-id',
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
                'duration': 180,
                'performer': 'Artist',
                'title': 'Song',
                'thumbnail': 'thumb-id',
                'disable_notification': True,
                'protect_content': True,
                'allow_paid_broadcast': False,
                'message_effect_id': 'effect',
                'suggested_post_parameters': {'x': 1},
                'reply_parameters': {'message_id': 9},
                'reply_markup': {'inline_keyboard': []},
            }

        asyncio.run(run())
