"""Tests for bot name/description/profile photo helpers (offline)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

from varna.bot import VarnaBot
from varna.client import VarnaClient
from varna.input_file import InputFile
from varna.models import (
    InputProfilePhotoAnimated,
    InputProfilePhotoStatic,
    VarnaBotDescription,
    VarnaBotName,
    VarnaBotShortDescription,
)


class TestProfileModels:
    def test_bot_name(self):
        model = VarnaBotName({'name': 'Varna'})

        assert model.name == 'Varna'

    def test_bot_description(self):
        model = VarnaBotDescription({'description': 'A bot'})

        assert model.description == 'A bot'

    def test_bot_short_description(self):
        model = VarnaBotShortDescription({'short_description': 'A bot'})

        assert model.short_description == 'A bot'

    def test_input_profile_photo_static(self):
        photo = InputProfilePhotoStatic(InputFile(b'JPG', filename='a.jpg'))

        assert photo.to_dict() == {
            'type': 'static',
            'photo': photo.photo,
        }

    def test_input_profile_photo_animated(self):
        animation = InputFile(b'MP4', filename='a.mp4')
        photo = InputProfilePhotoAnimated(
            animation,
            main_frame_timestamp=1.5,
        )

        assert photo.to_dict() == {
            'type': 'animated',
            'animation': animation,
            'main_frame_timestamp': 1.5,
        }

    def test_input_profile_photo_animated_default_timestamp(self):
        animation = InputFile(b'MP4', filename='a.mp4')
        photo = InputProfilePhotoAnimated(animation)

        assert photo.to_dict() == {
            'type': 'animated',
            'animation': animation,
        }


class TestClientProfileMethods:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_set_my_name_serializes_payload(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.set_my_name(
                name='Varna',
                language_code='es',
            )

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/setMyName'
            assert json.loads(body.decode('utf-8')) == {
                'name': 'Varna',
                'language_code': 'es',
            }

        asyncio.run(run())

    def test_get_my_name_forwards_language(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'name': 'Varna'}}
            )

            result = await client.get_my_name(language_code='es')

            assert result == {'name': 'Varna'}
            assert client.api_request.call_args.kwargs == {
                'language_code': 'es',
            }

        asyncio.run(run())

    def test_set_my_description_serializes_payload(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.set_my_description(
                description='A bot',
                language_code='en',
            )

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'description': 'A bot',
                'language_code': 'en',
            }

        asyncio.run(run())

    def test_get_my_description_forwards_language(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': {'description': 'A bot'},
                }
            )

            result = await client.get_my_description(language_code='en')

            assert result == {'description': 'A bot'}
            assert client.api_request.call_args.kwargs == {
                'language_code': 'en',
            }

        asyncio.run(run())

    def test_set_my_short_description_serializes_payload(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.set_my_short_description(
                short_description='A bot',
                language_code='en',
            )

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'short_description': 'A bot',
                'language_code': 'en',
            }

        asyncio.run(run())

    def test_get_my_short_description_forwards_language(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': {'short_description': 'A bot'},
                }
            )

            result = await client.get_my_short_description(
                language_code='en'
            )

            assert result == {'short_description': 'A bot'}
            assert client.api_request.call_args.kwargs == {
                'language_code': 'en',
            }

        asyncio.run(run())

    def test_set_my_profile_photo_static_uses_multipart(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.set_my_profile_photo(
                InputProfilePhotoStatic(
                    InputFile(b'JPG', filename='a.jpg')
                )
            )

            assert result is True

            url, body, timeout = client._post.call_args[0]
            kwargs = client._post.call_args.kwargs
            assert (
                url == 'https://api.telegram.org/botTOKEN/setMyProfilePhoto'
            )
            assert 'multipart/form-data; boundary=' in kwargs['content_type']
            assert b'JPG' in body
            assert b'name="photo0"; filename="a.jpg"' in body
            assert b'attach://photo0' in body
            assert b'"type": "static"' in body

        asyncio.run(run())

    def test_set_my_profile_photo_animated_with_timestamp(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.set_my_profile_photo(
                InputProfilePhotoAnimated(
                    InputFile(b'MP4', filename='a.mp4'),
                    main_frame_timestamp=1.5,
                )
            )

            assert result is True
            url, body, timeout = client._post.call_args[0]
            assert (
                url == 'https://api.telegram.org/botTOKEN/setMyProfilePhoto'
            )
            assert b'MP4' in body
            assert b'name="photo0"; filename="a.mp4"' in body
            assert b'attach://photo0' in body
            assert b'"type": "animated"' in body
            assert b'"main_frame_timestamp": 1.5' in body

        asyncio.run(run())

    def test_remove_my_profile_photo_sends_no_params(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.remove_my_profile_photo()

            assert result is True
            assert client.api_request.call_args.kwargs == {}

        asyncio.run(run())


class TestBotProfileMethods:
    def _bot(self):
        return VarnaBot(token='TOKEN')

    def test_set_my_name_delegates(self):
        async def run():
            bot = self._bot()
            bot.client.set_my_name = AsyncMock(return_value=True)

            result = await bot.set_my_name(name='Varna', language_code='es')

            assert result is True
            bot.client.set_my_name.assert_awaited_once()
            assert bot.client.set_my_name.call_args.kwargs == {
                'name': 'Varna',
                'language_code': 'es',
            }

        asyncio.run(run())

    def test_get_my_name_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.get_my_name = AsyncMock(
                return_value={'name': 'Varna'}
            )

            result = await bot.get_my_name(language_code='es')

            assert isinstance(result, VarnaBotName)
            assert result.name == 'Varna'

        asyncio.run(run())

    def test_set_my_description_delegates(self):
        async def run():
            bot = self._bot()
            bot.client.set_my_description = AsyncMock(return_value=True)

            result = await bot.set_my_description(description='A bot')

            assert result is True
            assert bot.client.set_my_description.call_args.kwargs == {
                'description': 'A bot',
                'language_code': None,
            }

        asyncio.run(run())

    def test_get_my_description_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.get_my_description = AsyncMock(
                return_value={'description': 'A bot'}
            )

            result = await bot.get_my_description()

            assert isinstance(result, VarnaBotDescription)
            assert result.description == 'A bot'

        asyncio.run(run())

    def test_set_my_short_description_delegates(self):
        async def run():
            bot = self._bot()
            bot.client.set_my_short_description = AsyncMock(
                return_value=True
            )

            result = await bot.set_my_short_description(
                short_description='A bot'
            )

            assert result is True
            assert (
                bot.client.set_my_short_description.call_args.kwargs
                == {
                    'short_description': 'A bot',
                    'language_code': None,
                }
            )

        asyncio.run(run())

    def test_get_my_short_description_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.get_my_short_description = AsyncMock(
                return_value={'short_description': 'A bot'}
            )

            result = await bot.get_my_short_description()

            assert isinstance(result, VarnaBotShortDescription)
            assert result.short_description == 'A bot'

        asyncio.run(run())

    def test_set_my_profile_photo_delegates(self):
        async def run():
            bot = self._bot()
            bot.client.set_my_profile_photo = AsyncMock(return_value=True)
            photo = InputProfilePhotoStatic(
                InputFile(b'JPG', filename='a.jpg')
            )

            result = await bot.set_my_profile_photo(photo)

            assert result is True
            bot.client.set_my_profile_photo.assert_awaited_once()
            assert bot.client.set_my_profile_photo.call_args.args == (
                photo,
            )

        asyncio.run(run())

    def test_remove_my_profile_photo_delegates(self):
        async def run():
            bot = self._bot()
            bot.client.remove_my_profile_photo = AsyncMock(return_value=True)

            result = await bot.remove_my_profile_photo()

            assert result is True
            bot.client.remove_my_profile_photo.assert_awaited_once()

        asyncio.run(run())
