"""Tests for ephemeral message support (offline)."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from varna.client import VarnaClient
from varna.models import VarnaMessage, VarnaUser

OUTGOING_EPHEMERAL_JSON = {
    'message_id': 0,
    'date': 1600000000,
    'from': {'id': 7, 'is_bot': True, 'first_name': 'bot'},
    'chat': {'id': -100123, 'type': 'supergroup'},
    'text': 'secret',
    'receiver_user': {'id': 42, 'is_bot': False, 'first_name': 'Ada'},
    'ephemeral_message_id': 1001,
    'is_from_offline': False,
}

INCOMING_EPHEMERAL_JSON = {
    'message_id': 0,
    'date': 1600000000,
    'from': {'id': 42, 'is_bot': False, 'first_name': 'Ada'},
    'chat': {'id': -100123, 'type': 'supergroup'},
    'text': '/secret',
    'ephemeral_message_id': 1001,
}


class TestVarnaMessageEphemeralParsing:
    def test_parses_ephemeral_fields(self):
        message = VarnaMessage(OUTGOING_EPHEMERAL_JSON)

        assert message.ephemeral_message_id == 1001
        assert message.is_from_offline is False
        assert message.is_ephemeral is True

        assert isinstance(message.receiver_user, VarnaUser)
        assert message.receiver_user.id == 42

    def test_defaults_for_regular_message(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hello',
            }
        )

        assert message.ephemeral_message_id is None
        assert message.receiver_user is None
        assert message.is_from_offline is False
        assert message.is_ephemeral is False

    def test_is_from_offline_is_parsed(self):
        message = VarnaMessage(
            {
                'message_id': 0,
                'date': 1600000000,
                'chat': {'id': -100123, 'type': 'supergroup'},
                'receiver_user': {
                    'id': 42,
                    'is_bot': False,
                    'first_name': 'Ada',
                },
                'ephemeral_message_id': 1001,
                'is_from_offline': True,
            }
        )

        assert message.is_from_offline is True
        assert message.is_ephemeral is True


class TestClientEphemeralMethods:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_edit_ephemeral_message_text_forwards_params(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.edit_ephemeral_message_text(
                -100123,
                42,
                1001,
                'nuevo',
                parse_mode='HTML',
            )

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100123,
                'receiver_user_id': 42,
                'ephemeral_message_id': 1001,
                'text': 'nuevo',
                'parse_mode': 'HTML',
                'entities': None,
                'link_preview_options': None,
                'reply_markup': None,
            }

        asyncio.run(run())

    def test_edit_ephemeral_message_media_forwards_params(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )
            media = {'type': 'photo', 'media': 'AgAC...'}

            result = await client.edit_ephemeral_message_media(
                -100123,
                42,
                1001,
                media,
            )

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100123,
                'receiver_user_id': 42,
                'ephemeral_message_id': 1001,
                'media': media,
                'reply_markup': None,
            }

        asyncio.run(run())

    def test_edit_ephemeral_message_caption_forwards_params(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.edit_ephemeral_message_caption(
                -100123,
                42,
                1001,
                caption='nuevo caption',
            )

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100123,
                'receiver_user_id': 42,
                'ephemeral_message_id': 1001,
                'caption': 'nuevo caption',
                'parse_mode': None,
                'caption_entities': None,
                'reply_markup': None,
            }

        asyncio.run(run())

    def test_edit_ephemeral_message_reply_markup_forwards_params(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.edit_ephemeral_message_reply_markup(
                -100123,
                42,
                1001,
            )

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100123,
                'receiver_user_id': 42,
                'ephemeral_message_id': 1001,
                'reply_markup': None,
            }

        asyncio.run(run())

    def test_delete_ephemeral_message_forwards_params(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.delete_ephemeral_message(-100123, 42, 1001)

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100123,
                'receiver_user_id': 42,
                'ephemeral_message_id': 1001,
            }

        asyncio.run(run())

    def test_send_message_forwards_receiver_and_callback_query(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 0}}
            )

            result = await client.send_message(
                -100123,
                'secret',
                receiver_user_id=42,
                callback_query_id='cb1',
            )

            assert result == {'message_id': 0}
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100123,
                'text': 'secret',
                'reply_to_message_id': None,
                'receiver_user_id': 42,
                'callback_query_id': 'cb1',
            }

        asyncio.run(run())


class TestVarnaMessageEphemeralHelpers:
    def _outgoing_message(self, bot=None):
        return VarnaMessage(OUTGOING_EPHEMERAL_JSON, bot=bot)

    def _incoming_message(self, bot=None):
        return VarnaMessage(INCOMING_EPHEMERAL_JSON, bot=bot)

    def test_edit_ephemeral_text_uses_receiver_and_ephemeral_id(self):
        async def run():
            calls = []

            class FakeBot:
                async def edit_ephemeral_message_text(
                    self,
                    chat,
                    receiver_user_id,
                    ephemeral_message_id,
                    text,
                    **kwargs,
                ):
                    calls.append(
                        (
                            chat,
                            receiver_user_id,
                            ephemeral_message_id,
                            text,
                            kwargs,
                        )
                    )
                    return True

            message = self._outgoing_message(FakeBot())

            result = await message.edit_ephemeral_text(
                'nuevo', parse_mode='HTML'
            )

            assert result is True
            assert calls == [
                (message.chat, 42, 1001, 'nuevo', {'parse_mode': 'HTML'}),
            ]

        asyncio.run(run())

    def test_edit_ephemeral_caption_uses_receiver_and_ephemeral_id(self):
        async def run():
            calls = []

            class FakeBot:
                async def edit_ephemeral_message_caption(
                    self,
                    chat,
                    receiver_user_id,
                    ephemeral_message_id,
                    *,
                    caption=None,
                    **kwargs,
                ):
                    calls.append(
                        (chat, receiver_user_id, ephemeral_message_id, caption)
                    )
                    return True

            message = self._outgoing_message(FakeBot())

            result = await message.edit_ephemeral_caption('nuevo')

            assert result is True
            assert calls == [(message.chat, 42, 1001, 'nuevo')]

        asyncio.run(run())

    def test_edit_ephemeral_reply_markup_removes_keyboard(self):
        async def run():
            calls = []

            class FakeBot:
                async def edit_ephemeral_message_reply_markup(
                    self,
                    chat,
                    receiver_user_id,
                    ephemeral_message_id,
                    *,
                    reply_markup=None,
                ):
                    calls.append(
                        (
                            chat,
                            receiver_user_id,
                            ephemeral_message_id,
                            reply_markup,
                        )
                    )
                    return True

            message = self._outgoing_message(FakeBot())

            await message.edit_ephemeral_reply_markup()

            assert calls == [(message.chat, 42, 1001, None)]

        asyncio.run(run())

    def test_delete_ephemeral_uses_receiver_and_ephemeral_id(self):
        async def run():
            calls = []

            class FakeBot:
                async def delete_ephemeral_message(
                    self, chat, receiver_user_id, ephemeral_message_id
                ):
                    calls.append(
                        (chat, receiver_user_id, ephemeral_message_id)
                    )
                    return True

            message = self._outgoing_message(FakeBot())

            result = await message.delete_ephemeral()

            assert result is True
            assert calls == [(message.chat, 42, 1001)]

        asyncio.run(run())

    def test_reply_ephemeral_targets_sender(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_message(self, chat, text, **kwargs):
                    calls.append((chat, text, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 0,
                            'date': 1600000000,
                            'chat': {'id': chat.id, 'type': 'supergroup'},
                            'text': text,
                            'receiver_user': {
                                'id': 42,
                                'is_bot': False,
                                'first_name': 'Ada',
                            },
                            'ephemeral_message_id': 1002,
                        },
                        bot=self,
                    )

            message = self._incoming_message(FakeBot())

            result = await message.reply_ephemeral('hola')

            assert isinstance(result, VarnaMessage)
            assert result.ephemeral_message_id == 1002
            assert result.is_ephemeral is True
            assert calls == [
                (
                    message.chat,
                    'hola',
                    {
                        'receiver_user_id': 42,
                        'reply_parameters': {'ephemeral_message_id': 1001},
                    },
                )
            ]

        asyncio.run(run())


class TestVarnaMessageEphemeralErrors:
    def test_edit_ephemeral_without_bot_raises(self):
        async def run():
            message = VarnaMessage(OUTGOING_EPHEMERAL_JSON)
            with pytest.raises(RuntimeError, match='no bot attached'):
                await message.edit_ephemeral_text('nuevo')

        asyncio.run(run())

    def test_edit_ephemeral_on_regular_message_raises(self):
        async def run():
            class FakeBot:
                pass

            message = VarnaMessage(
                {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hello',
                },
                bot=FakeBot(),
            )

            with pytest.raises(TypeError, match='not an ephemeral message'):
                await message.edit_ephemeral_text('nuevo')

        asyncio.run(run())

    def test_delete_ephemeral_on_regular_message_raises(self):
        async def run():
            class FakeBot:
                pass

            message = VarnaMessage(
                {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hello',
                },
                bot=FakeBot(),
            )

            with pytest.raises(TypeError, match='not an ephemeral message'):
                await message.delete_ephemeral()

        asyncio.run(run())

    def test_reply_ephemeral_without_sender_raises(self):
        async def run():
            class FakeBot:
                pass

            message = VarnaMessage(
                {
                    'message_id': 0,
                    'date': 1600000000,
                    'chat': {'id': -100123, 'type': 'supergroup'},
                    'ephemeral_message_id': 1001,
                },
                bot=FakeBot(),
            )

            with pytest.raises(TypeError, match='incoming ephemeral message'):
                await message.reply_ephemeral('hola')

        asyncio.run(run())
