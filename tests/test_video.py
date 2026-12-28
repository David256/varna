"""Tests for video upload, parsing, metadata and download (offline)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from varna.client import VarnaClient
from varna.input_file import InputFile
from varna.models import VarnaFile, VarnaMessage, VarnaPhotoSize, VarnaVideo

VIDEO_JSON = {
    'file_id': 'video-id',
    'file_unique_id': 'video-unique',
    'width': 1280,
    'height': 720,
    'duration': 30,
    'thumbnail': {
        'file_id': 'thumb-id',
        'file_unique_id': 'thumb-unique',
        'width': 320,
        'height': 180,
    },
    'cover': [
        {
            'file_id': 'cover-id',
            'file_unique_id': 'cover-unique',
            'width': 640,
            'height': 360,
        }
    ],
    'start_timestamp': 5,
    'file_name': 'movie.mp4',
    'mime_type': 'video/mp4',
    'file_size': 123456,
}


def video_message(bot=None, **extra):
    data = {
        'message_id': 80,
        'date': 1600000000,
        'chat': {'id': 13, 'type': 'private'},
        'video': VIDEO_JSON,
        'caption': 'the video',
    }
    data.update(extra)
    return VarnaMessage(data, bot=bot)


class TestVarnaVideo:
    def test_parses_full_video(self):
        video = VarnaVideo(VIDEO_JSON)

        assert video.file_id == 'video-id'
        assert video.file_unique_id == 'video-unique'
        assert video.width == 1280
        assert video.height == 720
        assert video.duration == 30
        assert video.start_timestamp == 5
        assert video.file_name == 'movie.mp4'
        assert video.mime_type == 'video/mp4'
        assert video.file_size == 123456

        assert isinstance(video.thumbnail, VarnaPhotoSize)
        assert video.thumbnail.file_id == 'thumb-id'
        assert len(video.cover) == 1
        assert video.cover[0].file_id == 'cover-id'

    def test_parses_minimal_video(self):
        video = VarnaVideo(
            {
                'file_id': 'video-id',
                'file_unique_id': 'video-unique',
                'width': 100,
                'height': 100,
                'duration': 1,
            }
        )

        assert video.thumbnail is None
        assert video.cover is None
        assert video.start_timestamp is None
        assert video.file_name is None
        assert video.mime_type is None
        assert video.file_size is None

    def test_file_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaVideo(
                {'file_unique_id': 'u', 'width': 1, 'height': 1, 'duration': 1}
            )

    def test_width_is_required(self):
        with pytest.raises(KeyError):
            VarnaVideo(
                {
                    'file_id': 'a',
                    'file_unique_id': 'u',
                    'height': 1,
                    'duration': 1,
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
                            'file_path': 'videos/movie.mp4',
                        },
                        bot=self,
                    )

            bot = FakeBot()
            video = VarnaVideo(VIDEO_JSON, bot=bot)

            file = await video.get_file()

            assert isinstance(file, VarnaFile)
            assert file.file_id == 'video-id'
            assert file.file_path == 'videos/movie.mp4'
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
                            'file_path': 'videos/movie.mp4',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    return b'MP4DATA'

            video = VarnaVideo(VIDEO_JSON, bot=FakeBot())

            assert await video.download() == b'MP4DATA'

        asyncio.run(run())

    def test_get_file_without_bot_raises(self):
        async def run():
            video = VarnaVideo(VIDEO_JSON)

            with pytest.raises(RuntimeError, match='no bot'):
                await video.get_file()

        asyncio.run(run())


class TestVarnaMessageVideo:
    def test_identifies_video_message(self):
        message = video_message()

        assert message.is_video is True
        assert isinstance(message.video, VarnaVideo)
        assert message.video.width == 1280
        assert message.caption == 'the video'

    def test_video_is_none_for_text_message(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hello',
            }
        )

        assert message.is_video is False
        assert message.video is None

    def test_send_video_returns_message(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_video(self, chat, video, **kwargs):
                    calls.append((chat, video, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 13, 'type': 'private'},
                            'video': VIDEO_JSON,
                        },
                        bot=self,
                    )

            bot = FakeBot()
            message = video_message(bot)

            result = await message.send_video('file-id', caption='here')

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 99
            assert result.bot is bot
            assert calls == [(message.chat, 'file-id', {'caption': 'here'})]

        asyncio.run(run())

    def test_reply_video_uses_reply_parameters(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_video(self, chat, video, **kwargs):
                    calls.append((chat, video, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 13, 'type': 'private'},
                            'video': VIDEO_JSON,
                        },
                        bot=self,
                    )

            message = video_message(FakeBot())

            await message.reply_video('file-id')

            assert calls == [
                (
                    message.chat,
                    'file-id',
                    {'reply_parameters': {'message_id': 80}},
                )
            ]

        asyncio.run(run())

    def test_send_video_without_bot_raises(self):
        async def run():
            message = video_message()

            with pytest.raises(RuntimeError, match='no bot'):
                await message.send_video('file-id')

        asyncio.run(run())

    def test_download_video_returns_bytes(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    assert file_id == 'video-id'
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'videos/movie.mp4',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    return b'MP4DATA'

            message = video_message(FakeBot())

            assert await message.download_video() == b'MP4DATA'

        asyncio.run(run())

    def test_download_video_without_video_raises(self):
        async def run():
            message = VarnaMessage(
                {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hello',
                }
            )

            with pytest.raises(TypeError, match='no video'):
                await message.download_video()

        asyncio.run(run())


class TestClientSendVideo:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_send_video_by_file_id_uses_json(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 1}}')
            )

            result = await client.send_video(10, 'file-id', caption='hello')

            assert result == {'message_id': 1}

            url, body, _timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/sendVideo'
            assert client._post.call_args.kwargs == {}
            assert json.loads(body.decode('utf-8')) == {
                'chat_id': 10,
                'video': 'file-id',
                'caption': 'hello',
            }

        asyncio.run(run())

    def test_send_video_uploads_input_file_as_multipart(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 2}}')
            )

            video = InputFile(b'MP4DATA', filename='movie.mp4')
            await client.send_video(10, video, caption='uploaded')

            url, body, _timeout = client._post.call_args[0]
            kwargs = client._post.call_args.kwargs

            assert url == 'https://api.telegram.org/botTOKEN/sendVideo'
            assert 'multipart/form-data; boundary=' in kwargs['content_type']
            assert b'MP4DATA' in body
            assert b'name="video"; filename="movie.mp4"' in body
            assert b'Content-Type: video/mp4' in body

        asyncio.run(run())

    def test_send_video_uploads_thumbnail_and_cover(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 3}}')
            )

            video = InputFile(b'MP4DATA', filename='movie.mp4')
            thumbnail = InputFile(b'THUMBDATA', filename='thumb.jpg')
            cover = InputFile(b'COVERDATA', filename='cover.jpg')

            await client.send_video(
                10,
                video,
                thumbnail=thumbnail,
                cover=cover,
            )

            body = client._post.call_args[0][1]

            assert b'name="video"; filename="movie.mp4"' in body
            assert b'name="thumbnail"; filename="thumb.jpg"' in body
            assert b'name="cover"; filename="cover.jpg"' in body
            assert b'COVERDATA' in body

        asyncio.run(run())

    def test_send_video_forwards_all_options(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 3}}
            )

            await client.send_video(
                10,
                'file-id',
                business_connection_id='b1',
                message_thread_id=5,
                direct_messages_topic_id=6,
                receiver_user_id=7,
                callback_query_id='cb1',
                duration=30,
                width=1280,
                height=720,
                thumbnail='thumb-id',
                cover='cover-id',
                start_timestamp=5,
                caption='cap',
                parse_mode='HTML',
                caption_entities=[{'type': 'bold', 'offset': 0, 'length': 3}],
                show_caption_above_media=True,
                has_spoiler=True,
                supports_streaming=True,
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
                'video': 'file-id',
                'business_connection_id': 'b1',
                'message_thread_id': 5,
                'direct_messages_topic_id': 6,
                'receiver_user_id': 7,
                'callback_query_id': 'cb1',
                'duration': 30,
                'width': 1280,
                'height': 720,
                'thumbnail': 'thumb-id',
                'cover': 'cover-id',
                'start_timestamp': 5,
                'caption': 'cap',
                'parse_mode': 'HTML',
                'caption_entities': [
                    {'type': 'bold', 'offset': 0, 'length': 3}
                ],
                'show_caption_above_media': True,
                'has_spoiler': True,
                'supports_streaming': True,
                'disable_notification': True,
                'protect_content': True,
                'allow_paid_broadcast': False,
                'message_effect_id': 'effect',
                'suggested_post_parameters': {'x': 1},
                'reply_parameters': {'message_id': 9},
                'reply_markup': {'inline_keyboard': []},
            }

        asyncio.run(run())
