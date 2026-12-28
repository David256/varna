"""Tests for document upload, parsing, metadata and download (offline)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from varna.bot import VarnaBot
from varna.client import VarnaClient
from varna.event import EventHandler, EventType
from varna.input_file import InputFile
from varna.models import VarnaDocument, VarnaFile, VarnaMessage, VarnaPhotoSize

DOCUMENT_JSON = {
    'file_id': 'doc-id',
    'file_unique_id': 'doc-unique',
    'thumbnail': {
        'file_id': 'thumb-id',
        'file_unique_id': 'thumb-unique',
        'width': 320,
        'height': 200,
        'file_size': 1024,
    },
    'file_name': 'report.pdf',
    'mime_type': 'application/pdf',
    'file_size': 2048,
}


def document_message(bot=None, **extra):
    data = {
        'message_id': 78,
        'date': 1600000000,
        'chat': {'id': 11, 'type': 'private'},
        'document': DOCUMENT_JSON,
        'caption': 'the document',
    }
    data.update(extra)
    return VarnaMessage(data, bot=bot)


class TestVarnaDocument:
    def test_parses_full_document(self):
        document = VarnaDocument(DOCUMENT_JSON)

        assert document.file_id == 'doc-id'
        assert document.file_unique_id == 'doc-unique'
        assert document.file_name == 'report.pdf'
        assert document.mime_type == 'application/pdf'
        assert document.file_size == 2048

        assert isinstance(document.thumbnail, VarnaPhotoSize)
        assert document.thumbnail.file_id == 'thumb-id'
        assert document.thumbnail.width == 320

    def test_parses_minimal_document(self):
        document = VarnaDocument(
            {'file_id': 'doc-id', 'file_unique_id': 'doc-unique'}
        )

        assert document.thumbnail is None
        assert document.file_name is None
        assert document.mime_type is None
        assert document.file_size is None

    def test_file_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaDocument({'file_unique_id': 'u'})

    def test_get_file_returns_varna_file(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'documents/report.pdf',
                        },
                        bot=self,
                    )

            bot = FakeBot()
            document = VarnaDocument(DOCUMENT_JSON, bot=bot)

            file = await document.get_file()

            assert isinstance(file, VarnaFile)
            assert file.file_id == 'doc-id'
            assert file.file_path == 'documents/report.pdf'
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
                            'file_path': 'documents/report.pdf',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    assert file_path == 'documents/report.pdf'
                    return b'PDFDATA'

            document = VarnaDocument(DOCUMENT_JSON, bot=FakeBot())

            assert await document.download() == b'PDFDATA'

        asyncio.run(run())

    def test_get_file_without_bot_raises(self):
        async def run():
            document = VarnaDocument(DOCUMENT_JSON)

            with pytest.raises(RuntimeError, match='no bot'):
                await document.get_file()

        asyncio.run(run())


class TestVarnaMessageDocument:
    def test_identifies_document_message(self):
        message = document_message()

        assert message.is_document is True
        assert isinstance(message.document, VarnaDocument)
        assert message.document.file_name == 'report.pdf'
        assert message.caption == 'the document'

    def test_document_is_none_for_text_message(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hello',
            }
        )

        assert message.is_document is False
        assert message.document is None

    def test_send_document_returns_message(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_document(self, chat, document, **kwargs):
                    calls.append((chat, document, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 11, 'type': 'private'},
                            'document': DOCUMENT_JSON,
                        },
                        bot=self,
                    )

            bot = FakeBot()
            message = document_message(bot)

            result = await message.send_document('file-id', caption='here')

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 99
            assert result.bot is bot
            assert calls == [(message.chat, 'file-id', {'caption': 'here'})]

        asyncio.run(run())

    def test_reply_document_uses_reply_parameters(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_document(self, chat, document, **kwargs):
                    calls.append((chat, document, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': 11, 'type': 'private'},
                            'document': DOCUMENT_JSON,
                        },
                        bot=self,
                    )

            message = document_message(FakeBot())

            await message.reply_document('file-id')

            assert calls == [
                (
                    message.chat,
                    'file-id',
                    {'reply_parameters': {'message_id': 78}},
                )
            ]

        asyncio.run(run())

    def test_send_document_without_bot_raises(self):
        async def run():
            message = document_message()

            with pytest.raises(RuntimeError, match='no bot'):
                await message.send_document('file-id')

        asyncio.run(run())

    def test_download_document_returns_bytes(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    assert file_id == 'doc-id'
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'documents/report.pdf',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    return b'PDFDATA'

            message = document_message(FakeBot())

            assert await message.download_document() == b'PDFDATA'

        asyncio.run(run())

    def test_download_document_without_document_raises(self):
        async def run():
            message = VarnaMessage(
                {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hello',
                }
            )

            with pytest.raises(TypeError, match='no document'):
                await message.download_document()

        asyncio.run(run())


class TestClientSendDocument:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_send_document_by_file_id_uses_json(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 1}}')
            )

            result = await client.send_document(
                10,
                'file-id',
                caption='hello',
            )

            assert result == {'message_id': 1}

            url, body, _timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/sendDocument'
            assert client._post.call_args.kwargs == {}
            assert json.loads(body.decode('utf-8')) == {
                'chat_id': 10,
                'document': 'file-id',
                'caption': 'hello',
            }

        asyncio.run(run())

    def test_send_document_uploads_input_file_as_multipart(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 2}}')
            )

            document = InputFile(b'PDFDATA', filename='report.pdf')
            await client.send_document(10, document, caption='uploaded')

            url, body, _timeout = client._post.call_args[0]
            kwargs = client._post.call_args.kwargs

            assert url == 'https://api.telegram.org/botTOKEN/sendDocument'
            assert 'multipart/form-data; boundary=' in kwargs['content_type']
            assert b'PDFDATA' in body
            assert b'name="document"; filename="report.pdf"' in body
            assert b'Content-Type: application/pdf' in body

        asyncio.run(run())

    def test_send_document_uploads_thumbnail_input_file(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"message_id": 3}}')
            )

            document = InputFile(b'PDFDATA', filename='report.pdf')
            thumbnail = InputFile(b'JPEGDATA', filename='thumb.jpg')

            await client.send_document(10, document, thumbnail=thumbnail)

            body = client._post.call_args[0][1]

            assert b'name="document"; filename="report.pdf"' in body
            assert b'name="thumbnail"; filename="thumb.jpg"' in body
            assert b'JPEGDATA' in body

        asyncio.run(run())

    def test_send_document_forwards_all_options(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 3}}
            )

            await client.send_document(
                10,
                'file-id',
                business_connection_id='b1',
                message_thread_id=5,
                direct_messages_topic_id=6,
                receiver_user_id=7,
                callback_query_id='cb1',
                thumbnail='thumb-id',
                caption='cap',
                parse_mode='HTML',
                caption_entities=[{'type': 'bold', 'offset': 0, 'length': 3}],
                disable_content_type_detection=True,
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
                'document': 'file-id',
                'business_connection_id': 'b1',
                'message_thread_id': 5,
                'direct_messages_topic_id': 6,
                'receiver_user_id': 7,
                'callback_query_id': 'cb1',
                'thumbnail': 'thumb-id',
                'caption': 'cap',
                'parse_mode': 'HTML',
                'caption_entities': [
                    {'type': 'bold', 'offset': 0, 'length': 3}
                ],
                'disable_content_type_detection': True,
                'disable_notification': True,
                'protect_content': True,
                'allow_paid_broadcast': False,
                'message_effect_id': 'effect',
                'suggested_post_parameters': {'x': 1},
                'reply_parameters': {'message_id': 9},
                'reply_markup': {'inline_keyboard': []},
            }

        asyncio.run(run())


class TestDocumentEventDispatch:
    def test_event_types_for_document(self):
        bot = VarnaBot(token='TOKEN')
        message = document_message()

        assert bot._event_types_for(message) == [
            EventType.MESSAGE,
            EventType.DOCUMENT,
        ]

    def test_document_listener_receives_document(self):
        async def main():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.DOCUMENT)
                async def on_document(self, message):
                    received.append(message.document.file_id)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_message(document_message())

            assert received == ['doc-id']

        asyncio.run(main())
