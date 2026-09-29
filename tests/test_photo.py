"""Tests for photo upload, parsing, metadata and download (offline)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest
from PIL import Image

from varna.client import VarnaClient
from varna.input_file import InputFile, to_input_file
from varna.models import VarnaFile, VarnaMessage, VarnaPhotoSize


PHOTO_SIZES = [
    {
        'file_id': 'small-id',
        'file_unique_id': 'small-unique',
        'width': 320,
        'height': 240,
        'file_size': 12345,
    },
    {
        'file_id': 'large-id',
        'file_unique_id': 'large-unique',
        'width': 1280,
        'height': 960,
        'file_size': 234567,
    },
]


def photo_message(bot=None, **extra):
    data = {
        'message_id': 77,
        'date': 1600000000,
        'chat': {'id': 10, 'type': 'private'},
        'photo': PHOTO_SIZES,
        'caption': 'look at this',
        'media_group_id': 'mg-1',
    }
    data.update(extra)
    return VarnaMessage(data, bot=bot)


class TestInputFile:
    def test_reads_path(self, tmp_path):
        path = tmp_path / 'photo.jpg'
        path.write_bytes(b'JPEGDATA')

        input_file = InputFile(path)

        assert input_file.filename == 'photo.jpg'
        assert input_file.content_type == 'image/jpeg'
        assert input_file.read() == b'JPEGDATA'

    def test_reads_bytes_with_custom_metadata(self):
        input_file = InputFile(
            b'RAW',
            filename='avatar.png',
            content_type='image/png',
        )

        assert input_file.filename == 'avatar.png'
        assert input_file.content_type == 'image/png'
        assert input_file.read() == b'RAW'

    def test_reads_file_like_object(self):
        class FileLike:
            name = 'image.gif'

            def read(self):
                return b'GIFDATA'

        input_file = InputFile(FileLike())

        assert input_file.filename == 'image.gif'
        assert input_file.content_type == 'image/gif'
        assert input_file.read() == b'GIFDATA'

    def test_defaults_content_type_to_octet_stream(self):
        input_file = InputFile(b'data', filename='data')

        assert input_file.content_type == 'application/octet-stream'

    def test_to_input_file_wraps_bytes(self):
        input_file = to_input_file(b'RAW')

        assert isinstance(input_file, InputFile)
        assert input_file.read() == b'RAW'

    def test_to_input_file_serializes_pillow_image(self):
        image = Image.new('RGB', (4, 4), color=(255, 0, 0))

        input_file = to_input_file(image)

        assert input_file.filename == 'photo.jpg'
        assert input_file.content_type == 'image/jpeg'
        assert input_file.read()[:2] == b'\xff\xd8'  # JPEG SOI marker

    def test_to_input_file_converts_rgba_to_rgb(self):
        image = Image.new('RGBA', (4, 4), color=(255, 0, 0, 128))

        input_file = to_input_file(image)

        assert input_file.filename == 'photo.jpg'
        assert input_file.read()[:2] == b'\xff\xd8'

    def test_to_input_file_pillow_custom_extension(self):
        image = Image.new('RGB', (4, 4), color=(255, 0, 0))

        input_file = to_input_file(image, extension='.jpeg')

        assert input_file.filename == 'photo.jpeg'
        assert input_file.content_type == 'image/jpeg'
        assert input_file.read()[:2] == b'\xff\xd8'

    def test_to_input_file_pillow_extension_controls_save_format(self):
        image = Image.new('RGB', (4, 4), color=(255, 0, 0))

        input_file = to_input_file(image, extension='png')

        assert input_file.filename == 'photo.png'
        assert input_file.content_type == 'image/png'
        assert input_file.read()[:8] == b'\x89PNG\r\n\x1a\n'

    def test_to_input_file_rejects_unsupported_sources(self):
        with pytest.raises(TypeError, match='unsupported'):
            to_input_file(42)


class TestVarnaPhotoSize:
    def test_parses_full_photo_size(self):
        size = VarnaPhotoSize(PHOTO_SIZES[0])

        assert size.file_id == 'small-id'
        assert size.file_unique_id == 'small-unique'
        assert size.width == 320
        assert size.height == 240
        assert size.file_size == 12345
        assert size.area == 320 * 240

    def test_parses_minimal_photo_size(self):
        size = VarnaPhotoSize({'file_id': 'only-id'})

        assert size.file_id == 'only-id'
        assert size.file_unique_id is None
        assert size.width is None
        assert size.height is None
        assert size.file_size is None
        assert size.area == 0

    def test_file_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaPhotoSize({'width': 1, 'height': 1})

    def test_get_file_returns_varna_file(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_size': 9,
                            'file_path': 'photos/file.jpg',
                        },
                        bot=self,
                    )

            bot = FakeBot()
            size = VarnaPhotoSize(PHOTO_SIZES[0], bot=bot)

            file = await size.get_file()

            assert isinstance(file, VarnaFile)
            assert file.file_id == 'small-id'
            assert file.file_path == 'photos/file.jpg'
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
                            'file_path': 'photos/file.jpg',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    assert file_path == 'photos/file.jpg'
                    return b'PHOTOBYTES'

            bot = FakeBot()
            size = VarnaPhotoSize(PHOTO_SIZES[1], bot=bot)

            result = await size.download()

            assert result == b'PHOTOBYTES'

        asyncio.run(run())

    def test_get_file_without_bot_raises(self):
        async def run():
            size = VarnaPhotoSize(PHOTO_SIZES[0])

            with pytest.raises(RuntimeError, match='no bot'):
                await size.get_file()

        asyncio.run(run())


class TestVarnaFile:
    def test_parses_full_file(self):
        file = VarnaFile(
            {
                'file_id': 'f1',
                'file_unique_id': 'u1',
                'file_size': 123,
                'file_path': 'photos/x.jpg',
            }
        )

        assert file.file_id == 'f1'
        assert file.file_unique_id == 'u1'
        assert file.file_size == 123
        assert file.file_path == 'photos/x.jpg'

    def test_download_calls_bot(self):
        async def run():
            class FakeBot:
                async def download_file(self, file_path):
                    return b'DATA'

            file = VarnaFile(
                {
                    'file_id': 'f1',
                    'file_unique_id': 'u1',
                    'file_path': 'photos/x.jpg',
                },
                bot=FakeBot(),
            )

            assert file.can_download is True
            assert await file.download() == b'DATA'

        asyncio.run(run())

    def test_download_without_bot_raises(self):
        async def run():
            file = VarnaFile(
                {
                    'file_id': 'f1',
                    'file_unique_id': 'u1',
                    'file_path': 'photos/x.jpg',
                }
            )

            with pytest.raises(RuntimeError, match='no bot'):
                await file.download()

        asyncio.run(run())

    def test_download_without_path_raises(self):
        async def run():
            file = VarnaFile(
                {'file_id': 'f1', 'file_unique_id': 'u1'},
                bot=object(),
            )

            assert file.can_download is False
            with pytest.raises(RuntimeError, match='no file_path'):
                await file.download()

        asyncio.run(run())


class TestVarnaMessagePhoto:
    def test_identifies_photo_message(self):
        message = photo_message()

        assert message.is_photo is True
        assert len(message.photo) == 2
        assert all(isinstance(size, VarnaPhotoSize) for size in message.photo)
        assert message.caption == 'look at this'
        assert message.media_group_id == 'mg-1'

    def test_photo_is_none_for_text_message(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hello',
            }
        )

        assert message.is_photo is False
        assert message.photo is None
        assert message.largest_photo is None

    def test_largest_photo(self):
        message = photo_message()

        assert message.largest_photo.file_id == 'large-id'

    def test_send_photo_returns_message(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_photo(self, chat, photo, **kwargs):
                    calls.append((chat, photo, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 10, 'type': 'private'},
                            'photo': PHOTO_SIZES,
                        },
                        bot=self,
                    )

            bot = FakeBot()
            message = photo_message(bot)

            result = await message.send_photo('file-id', caption='hi')

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 99
            assert result.bot is bot
            assert calls == [
                (message.chat, 'file-id', {'caption': 'hi'})
            ]

        asyncio.run(run())

    def test_reply_photo_uses_reply_parameters(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_photo(self, chat, photo, **kwargs):
                    calls.append((chat, photo, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 10, 'type': 'private'},
                            'photo': PHOTO_SIZES,
                        },
                        bot=self,
                    )

            bot = FakeBot()
            message = photo_message(bot)

            await message.reply_photo('file-id')

            assert calls == [
                (
                    message.chat,
                    'file-id',
                    {'reply_parameters': {'message_id': 77}},
                )
            ]

        asyncio.run(run())

    def test_send_photo_without_bot_raises(self):
        async def run():
            message = photo_message()

            with pytest.raises(RuntimeError, match='no bot'):
                await message.send_photo('file-id')

        asyncio.run(run())

    def test_download_photo_returns_bytes(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    assert file_id == 'large-id'
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'photos/large.jpg',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    assert file_path == 'photos/large.jpg'
                    return b'LARGE'

            message = photo_message(FakeBot())

            assert await message.download_photo() == b'LARGE'

        asyncio.run(run())

    def test_download_photo_without_photo_raises(self):
        async def run():
            message = VarnaMessage(
                {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hello',
                }
            )

            with pytest.raises(TypeError, match='no photo'):
                await message.download_photo()

        asyncio.run(run())


class TestClientSendPhoto:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_send_photo_by_file_id_uses_json(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 1}}')
            )

            result = await client.send_photo(
                10,
                'file-id',
                caption='hello',
                has_spoiler=True,
            )

            assert result == {'message_id': 1}

            url, body, timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/sendPhoto'
            assert client._post.call_args.kwargs == {}
            assert json.loads(body.decode('utf-8')) == {
                'chat_id': 10,
                'photo': 'file-id',
                'caption': 'hello',
                'has_spoiler': True,
            }

        asyncio.run(run())

    def test_send_photo_accepts_raw_bytes(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 9}}')
            )

            await client.send_photo(10, b'RAWDATA', caption='bytes')

            body = client._post.call_args[0][1]
            assert b'RAWDATA' in body
            assert b'name="photo"' in body

        asyncio.run(run())

    def test_send_photo_accepts_pillow_image(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 10}}')
            )

            image = Image.new('RGB', (4, 4), color='green')

            await client.send_photo(10, image)

            body = client._post.call_args[0][1]
            assert b'\xff\xd8' in body  # JPEG data
            assert b'filename="photo.jpg"' in body

        asyncio.run(run())

    def test_send_photo_uploads_input_file_as_multipart(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 2}}')
            )

            photo = InputFile(b'IMAGEDATA', filename='photo.jpg')

            await client.send_photo(10, photo, caption='uploaded')

            url, body, timeout = client._post.call_args[0]
            kwargs = client._post.call_args.kwargs

            assert url == 'https://api.telegram.org/botTOKEN/sendPhoto'
            assert 'multipart/form-data; boundary=' in kwargs['content_type']

            boundary = kwargs['content_type'].split('boundary=')[1]
            body_text = body.decode('utf-8')

            assert b'IMAGEDATA' in body
            assert f'name="photo"; filename="photo.jpg"'.encode() in body
            assert b'Content-Type: image/jpeg' in body
            assert f'--{boundary}--'.encode() in body

        asyncio.run(run())

    def test_send_photo_multipart_preserves_caption_newlines(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 2}}')
            )

            photo = InputFile(b'IMAGEDATA', filename='photo.jpg')
            caption = 'line one\nline two'

            await client.send_photo(10, photo, caption=caption)

            body = client._post.call_args[0][1]

            # The raw newline must reach Telegram as-is.
            assert b'line one\nline two' in body
            assert b'line one\\nline two' not in body
            assert b'\"line one' not in body

        asyncio.run(run())

    def test_send_photo_forwards_all_options(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 3}}
            )

            await client.send_photo(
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
                show_caption_above_media=True,
                has_spoiler=False,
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
                'photo': 'file-id',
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
                'show_caption_above_media': True,
                'has_spoiler': False,
                'disable_notification': True,
                'protect_content': True,
                'allow_paid_broadcast': False,
                'message_effect_id': 'effect',
                'suggested_post_parameters': {'x': 1},
                'reply_parameters': {'message_id': 9},
                'reply_markup': {'inline_keyboard': []},
            }

        asyncio.run(run())


class TestClientGetFile:
    def test_get_file_forwards_file_id(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': {
                        'file_id': 'f1',
                        'file_unique_id': 'u1',
                        'file_path': 'photos/x.jpg',
                    },
                }
            )

            result = await client.get_file('f1')

            assert result['file_path'] == 'photos/x.jpg'
            assert client.api_request.call_args.kwargs == {'file_id': 'f1'}

        asyncio.run(run())


class TestClientDownloadFile:
    def test_download_file_returns_bytes(self):
        async def run():
            client = VarnaClient('TOKEN')
            client._get = MagicMock(return_value=(200, b'FILEDATA'))

            result = await client.download_file('photos/x.jpg')

            assert result == b'FILEDATA'
            url, timeout = client._get.call_args[0]
            assert (
                url
                == 'https://api.telegram.org/file/botTOKEN/photos/x.jpg'
            )

        asyncio.run(run())

    def test_download_file_raises_on_http_error(self):
        async def run():
            from varna.client import TelegramError

            client = VarnaClient('TOKEN')
            client._get = MagicMock(return_value=(404, b'not found'))

            with pytest.raises(TelegramError, match='404'):
                await client.download_file('photos/missing.jpg')

        asyncio.run(run())
