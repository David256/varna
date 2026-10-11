"""Tests for sticker set models, client methods and bot methods (offline)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from varna.client import VarnaClient
from varna.input_file import InputFile
from varna.models import (
    VarnaFile,
    VarnaInputSticker,
    VarnaMaskPosition,
    VarnaSticker,
    VarnaStickerSet,
)

from varna.bot import VarnaBot


STICKER_JSON = {
    'file_id': 'sticker-id',
    'file_unique_id': 'sticker-unique',
    'type': 'regular',
    'width': 512,
    'height': 512,
    'is_animated': False,
    'is_video': False,
    'emoji': '👍',
}


STICKER_SET_JSON = {
    'name': 'thumbsup_by_bot',
    'title': 'Thumbs Up',
    'sticker_type': 'regular',
    'stickers': [STICKER_JSON],
    'thumbnail': {
        'file_id': 'thumb-id',
        'file_unique_id': 'thumb-unique',
        'width': 100,
        'height': 100,
    },
}


class TestVarnaStickerSet:
    def test_parses_full_sticker_set(self):
        sticker_set = VarnaStickerSet(STICKER_SET_JSON)

        assert sticker_set.name == 'thumbsup_by_bot'
        assert sticker_set.title == 'Thumbs Up'
        assert sticker_set.sticker_type == 'regular'
        assert len(sticker_set.stickers) == 1
        assert isinstance(sticker_set.stickers[0], VarnaSticker)
        assert sticker_set.stickers[0].file_id == 'sticker-id'
        assert sticker_set.thumbnail.file_id == 'thumb-id'

    def test_parses_minimal_sticker_set(self):
        sticker_set = VarnaStickerSet(
            {
                'name': 'masks_by_bot',
                'title': 'Masks',
                'sticker_type': 'mask',
                'stickers': [],
            }
        )

        assert sticker_set.stickers == []
        assert sticker_set.thumbnail is None

    def test_stickers_share_bot(self):
        class FakeBot:
            pass

        bot = FakeBot()
        sticker_set = VarnaStickerSet(STICKER_SET_JSON, bot=bot)

        assert sticker_set.stickers[0].bot is bot
        assert sticker_set.thumbnail.bot is bot
        assert sticker_set.bot is bot


class TestVarnaInputSticker:
    def test_to_dict_full(self):
        sticker = VarnaInputSticker(
            'file-id',
            'static',
            ['😷'],
            mask_position=VarnaMaskPosition(
                {
                    'point': 'eyes',
                    'x_shift': -0.5,
                    'y_shift': 0.25,
                    'scale': 1.5,
                }
            ),
            keywords=['mask', 'face'],
        )

        assert sticker.to_dict() == {
            'sticker': 'file-id',
            'format': 'static',
            'emoji_list': ['😷'],
            'mask_position': {
                'point': 'eyes',
                'x_shift': -0.5,
                'y_shift': 0.25,
                'scale': 1.5,
            },
            'keywords': ['mask', 'face'],
        }

    def test_to_dict_minimal(self):
        sticker = VarnaInputSticker('file-id', 'static', ['👍'])

        assert sticker.to_dict() == {
            'sticker': 'file-id',
            'format': 'static',
            'emoji_list': ['👍'],
        }

    def test_rejects_empty_sticker(self):
        with pytest.raises(ValueError, match='sticker'):
            VarnaInputSticker('', 'static', ['👍'])

    def test_rejects_invalid_format(self):
        with pytest.raises(ValueError, match='format'):
            VarnaInputSticker('file-id', 'gif', ['👍'])

    def test_rejects_empty_emoji_list(self):
        with pytest.raises(ValueError, match='emoji_list'):
            VarnaInputSticker('file-id', 'static', [])


class TestClientStickerSet:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_get_sticker_set(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"name": "set"}}')
            )

            result = await client.get_sticker_set('set_by_bot')

            assert result == {'name': 'set'}
            url, body, timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/getStickerSet'
            assert json.loads(body.decode('utf-8')) == {'name': 'set_by_bot'}

        asyncio.run(run())

    def test_get_custom_emoji_stickers(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": []}')
            )

            result = await client.get_custom_emoji_stickers(['emoji-1'])

            assert result == []
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/getCustomEmojiStickers'
            )
            assert json.loads(body.decode('utf-8')) == {
                'custom_emoji_ids': ['emoji-1']
            }

        asyncio.run(run())

    def test_upload_sticker_file_uses_multipart(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"file_id": "f"}}')
            )

            sticker = InputFile(b'WEBPDATA', filename='sticker.webp')
            await client.upload_sticker_file(10, sticker, 'static')

            url, body, timeout = client._post.call_args[0]
            kwargs = client._post.call_args.kwargs

            assert url == (
                'https://api.telegram.org/botTOKEN/uploadStickerFile'
            )
            assert 'multipart/form-data; boundary=' in kwargs['content_type']
            assert b'WEBPDATA' in body
            assert b'name="sticker"; filename="sticker.webp"' in body

        asyncio.run(run())

    def test_create_new_sticker_set_serializes_input_stickers(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            stickers = [
                VarnaInputSticker(
                    'file-id',
                    'static',
                    ['👍'],
                    keywords=['yes'],
                )
            ]
            result = await client.create_new_sticker_set(
                10,
                'set_by_bot',
                'My Set',
                stickers,
                sticker_type='regular',
                needs_repainting=False,
            )

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/createNewStickerSet'
            )
            assert json.loads(body.decode('utf-8')) == {
                'user_id': 10,
                'name': 'set_by_bot',
                'title': 'My Set',
                'stickers': [
                    {
                        'sticker': 'file-id',
                        'format': 'static',
                        'emoji_list': ['👍'],
                        'keywords': ['yes'],
                    }
                ],
                'sticker_type': 'regular',
                'needs_repainting': False,
            }

        asyncio.run(run())

    def test_add_sticker_to_set(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            sticker = VarnaInputSticker('file-id', 'static', ['👍'])
            result = await client.add_sticker_to_set(10, 'set', sticker)

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/addStickerToSet'
            assert json.loads(body.decode('utf-8')) == {
                'user_id': 10,
                'name': 'set',
                'sticker': {
                    'sticker': 'file-id',
                    'format': 'static',
                    'emoji_list': ['👍'],
                },
            }

        asyncio.run(run())

    def test_set_sticker_position_in_set(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.set_sticker_position_in_set('file-id', 3)

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/setStickerPositionInSet'
            )
            assert json.loads(body.decode('utf-8')) == {
                'sticker': 'file-id',
                'position': 3,
            }

        asyncio.run(run())

    def test_delete_sticker_from_set(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.delete_sticker_from_set('file-id')

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/deleteStickerFromSet'
            )
            assert json.loads(body.decode('utf-8')) == {'sticker': 'file-id'}

        asyncio.run(run())

    def test_replace_sticker_in_set(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            sticker = VarnaInputSticker('new-id', 'static', ['🎉'])
            result = await client.replace_sticker_in_set(
                10, 'set', 'old-id', sticker
            )

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/replaceStickerInSet'
            )
            assert json.loads(body.decode('utf-8')) == {
                'user_id': 10,
                'name': 'set',
                'old_sticker': 'old-id',
                'sticker': {
                    'sticker': 'new-id',
                    'format': 'static',
                    'emoji_list': ['🎉'],
                },
            }

        asyncio.run(run())

    def test_set_sticker_emoji_list(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.set_sticker_emoji_list(
                'file-id', ['😀', '😂']
            )

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/setStickerEmojiList'
            )
            assert json.loads(body.decode('utf-8')) == {
                'sticker': 'file-id',
                'emoji_list': ['😀', '😂'],
            }

        asyncio.run(run())

    def test_set_sticker_keywords_omits_none(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.set_sticker_keywords('file-id')

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/setStickerKeywords'
            )
            assert json.loads(body.decode('utf-8')) == {'sticker': 'file-id'}

        asyncio.run(run())

    def test_set_sticker_mask_position_serializes(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            mask_position = VarnaMaskPosition(
                {
                    'point': 'forehead',
                    'x_shift': 0.1,
                    'y_shift': -0.2,
                    'scale': 2.0,
                }
            )
            result = await client.set_sticker_mask_position(
                'file-id',
                mask_position=mask_position,
            )

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/setStickerMaskPosition'
            )
            assert json.loads(body.decode('utf-8')) == {
                'sticker': 'file-id',
                'mask_position': {
                    'point': 'forehead',
                    'x_shift': 0.1,
                    'y_shift': -0.2,
                    'scale': 2.0,
                },
            }

        asyncio.run(run())

    def test_set_sticker_set_title(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.set_sticker_set_title('set', 'New Title')

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/setStickerSetTitle'
            )
            assert json.loads(body.decode('utf-8')) == {
                'name': 'set',
                'title': 'New Title',
            }

        asyncio.run(run())

    def test_set_sticker_set_thumbnail_uses_json_for_file_id(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.set_sticker_set_thumbnail(
                'set', 10, 'thumb-id', 'static'
            )

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/setStickerSetThumbnail'
            )
            assert json.loads(body.decode('utf-8')) == {
                'name': 'set',
                'user_id': 10,
                'thumbnail': 'thumb-id',
                'format': 'static',
            }

        asyncio.run(run())

    def test_set_custom_emoji_sticker_set_thumbnail(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.set_custom_emoji_sticker_set_thumbnail(
                'set', custom_emoji_id='emoji-id'
            )

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/'
                'setCustomEmojiStickerSetThumbnail'
            )
            assert json.loads(body.decode('utf-8')) == {
                'name': 'set',
                'custom_emoji_id': 'emoji-id',
            }

        asyncio.run(run())

    def test_delete_sticker_set(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.delete_sticker_set('set')

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == (
                'https://api.telegram.org/botTOKEN/deleteStickerSet'
            )
            assert json.loads(body.decode('utf-8')) == {'name': 'set'}

        asyncio.run(run())


class TestBotStickerSet:
    def _bot(self):
        return VarnaBot(token='TOKEN')

    def test_get_sticker_set_delegates_and_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.get_sticker_set = AsyncMock(
                return_value=STICKER_SET_JSON
            )

            result = await bot.get_sticker_set('set_by_bot')

            assert isinstance(result, VarnaStickerSet)
            assert result.name == 'thumbsup_by_bot'
            assert result.stickers[0].bot is bot
            bot.client.get_sticker_set.assert_awaited_once_with('set_by_bot')

        asyncio.run(run())

    def test_get_custom_emoji_stickers_delegates_and_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.get_custom_emoji_stickers = AsyncMock(
                return_value=[STICKER_JSON]
            )

            result = await bot.get_custom_emoji_stickers(['emoji-1'])

            assert len(result) == 1
            assert isinstance(result[0], VarnaSticker)
            assert result[0].bot is bot
            bot.client.get_custom_emoji_stickers.assert_awaited_once_with(
                ['emoji-1']
            )

        asyncio.run(run())

    def test_upload_sticker_file_delegates_and_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.upload_sticker_file = AsyncMock(
                return_value={
                    'file_id': 'f',
                    'file_unique_id': 'u',
                    'file_path': 'stickers/file.webp',
                }
            )

            sticker = InputFile(b'WEBPDATA', filename='sticker.webp')
            result = await bot.upload_sticker_file(10, sticker, 'static')

            assert isinstance(result, VarnaFile)
            assert result.file_id == 'f'
            assert result.bot is bot
            bot.client.upload_sticker_file.assert_awaited_once_with(
                10, sticker, 'static'
            )

        asyncio.run(run())

    def test_create_new_sticker_set_delegates(self):
        async def run():
            bot = self._bot()
            bot.client.create_new_sticker_set = AsyncMock(return_value=True)

            sticker = VarnaInputSticker('file-id', 'static', ['👍'])
            result = await bot.create_new_sticker_set(
                10,
                'set',
                'Title',
                [sticker],
                sticker_type='regular',
            )

            assert result is True
            bot.client.create_new_sticker_set.assert_awaited_once_with(
                10,
                'set',
                'Title',
                [sticker],
                sticker_type='regular',
                needs_repainting=None,
            )

        asyncio.run(run())

    def test_add_sticker_to_set_delegates(self):
        async def run():
            bot = self._bot()
            bot.client.add_sticker_to_set = AsyncMock(return_value=True)

            sticker = VarnaInputSticker('file-id', 'static', ['👍'])
            result = await bot.add_sticker_to_set(10, 'set', sticker)

            assert result is True
            bot.client.add_sticker_to_set.assert_awaited_once_with(
                10, 'set', sticker
            )

        asyncio.run(run())

    def test_delete_sticker_set_delegates(self):
        async def run():
            bot = self._bot()
            bot.client.delete_sticker_set = AsyncMock(return_value=True)

            result = await bot.delete_sticker_set('set')

            assert result is True
            bot.client.delete_sticker_set.assert_awaited_once_with('set')

        asyncio.run(run())
