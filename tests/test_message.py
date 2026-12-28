"""Tests for VarnaMessage (offline parsing and outbound helpers)."""

import asyncio

import pytest

from varna.models import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    VarnaChat,
    VarnaMessage,
    VarnaUser,
    emoji_reaction,
)

FULL_MESSAGE_JSON = {
    'message_id': 1234,
    'date': 1600000000,
    'from': {
        'id': 42,
        'is_bot': False,
        'first_name': 'Ada',
        'last_name': 'Lovelace',
        'username': 'ada',
    },
    'chat': {
        'id': 111111,
        'type': 'private',
        'first_name': 'Ada',
        'last_name': 'Lovelace',
        'username': 'ada',
    },
    'text': '/start hello world',
    'entities': [
        {'type': 'bot_command', 'offset': 0, 'length': 6},
    ],
}


class FakeBot:
    """Records calls to ``send_message`` without touching the network."""

    def __init__(self):
        self.calls = []

    async def send_message(self, chat, text, **kwargs):
        self.calls.append((chat, text, kwargs))
        return VarnaMessage(
            {
                'message_id': 999,
                'date': 1600000000,
                'chat': {'id': chat.id, 'type': 'private'},
                'text': text,
            },
            bot=self,
        )


class TestVarnaMessageParsing:
    def test_parses_full_message(self):
        message = VarnaMessage(FULL_MESSAGE_JSON)

        assert message.message_id == 1234
        assert message.date == 1600000000
        assert message.text == '/start hello world'

        assert isinstance(message.chat, VarnaChat)
        assert message.chat.id == 111111

        assert isinstance(message.from_user, VarnaUser)
        assert message.from_user.id == 42
        assert message.from_user.username == 'ada'

    def test_parses_minimal_message_without_sender(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hello',
            }
        )

        assert message.from_user is None
        assert message.text == 'hello'
        assert message.entities == []
        assert message.command is None

    def test_entities_default_to_empty_list(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
            }
        )
        assert message.entities == []
        assert message.text is None

    def test_parses_replied_message(self):
        message = VarnaMessage(
            {
                'message_id': 2,
                'date': 1600000001,
                'chat': {'id': 111111, 'type': 'private'},
                'text': 'reply',
                'reply_to_message': {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 111111, 'type': 'private'},
                    'text': 'original',
                },
            }
        )

        replied = message.replied_message
        assert isinstance(replied, VarnaMessage)
        assert replied.message_id == 1
        assert replied.text == 'original'
        assert replied.chat.id == 111111

    def test_replied_message_defaults_to_none(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
            }
        )
        assert message.replied_message is None

    def test_replied_message_receives_bot(self):
        bot = object()
        message = VarnaMessage(
            {
                'message_id': 2,
                'date': 1600000001,
                'chat': {'id': 1, 'type': 'private'},
                'reply_to_message': {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                },
            },
            bot=bot,
        )

        assert message.replied_message is not None
        assert message.replied_message.bot is bot

    def test_message_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaMessage({'date': 1, 'chat': {'id': 1, 'type': 'private'}})

    def test_chat_is_required(self):
        with pytest.raises(KeyError):
            VarnaMessage({'message_id': 1, 'date': 1})


class TestVarnaMessageCommand:
    def test_builds_command_from_text(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': '/start arg1',
            }
        )

        assert message.command is not None
        assert message.command.command == 'start'
        assert message.command.args == ['arg1']

    def test_no_command_for_plain_text(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hello',
            }
        )
        assert message.command is None


class TestVarnaMessageUrls:
    def _message(self, text, entities):
        return VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': text,
                'entities': entities,
            }
        )

    def test_extracts_url_entities(self):
        message = self._message(
            'visit https://example.com now',
            [
                {'type': 'url', 'offset': 6, 'length': 19},
            ],
        )
        assert message.urls == ['https://example.com']

    def test_extracts_multiple_urls(self):
        message = self._message(
            'a https://a.com b https://b.com',
            [
                {'type': 'url', 'offset': 2, 'length': 13},
                {'type': 'url', 'offset': 18, 'length': 13},
            ],
        )
        assert message.urls == ['https://a.com', 'https://b.com']

    def test_extracts_text_link_entities(self):
        message = self._message(
            'click here',
            [
                {
                    'type': 'text_link',
                    'offset': 0,
                    'length': 10,
                    'url': 'https://example.com',
                },
            ],
        )
        assert message.urls == ['https://example.com']

    def test_no_entities_returns_empty_list(self):
        message = self._message('no links here', [])
        assert message.urls == []

    def test_no_text_returns_empty_list(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'entities': [{'type': 'url', 'offset': 0, 'length': 10}],
            }
        )
        assert message.urls == []


class TestVarnaMessageSending:
    def _message(self, bot=None):
        return VarnaMessage(
            {
                'message_id': 1234,
                'date': 1600000000,
                'chat': {'id': 111111, 'type': 'private'},
                'text': 'hello',
            },
            bot=bot,
        )

    def test_send_text_uses_chat(self):
        async def run():
            bot = FakeBot()
            message = self._message(bot)

            result = await message.send_text('hola')

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 999
            assert result.text == 'hola'
            assert result.chat.id == 111111
            assert result.bot is bot
            assert bot.calls == [(message.chat, 'hola', {})]

        asyncio.run(run())

    def test_reply_passes_reply_to_message_id(self):
        async def run():
            bot = FakeBot()
            message = self._message(bot)

            result = await message.reply('hola')

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 999
            assert bot.calls == [
                (message.chat, 'hola', {'reply_to_message_id': 1234})
            ]

        asyncio.run(run())

    def test_send_text_without_bot_raises(self):
        async def run():
            message = self._message()
            with pytest.raises(RuntimeError, match='no bot attached'):
                await message.send_text('hola')

        asyncio.run(run())

    def test_reply_without_bot_raises(self):
        async def run():
            message = self._message()
            with pytest.raises(RuntimeError, match='no bot attached'):
                await message.reply('hola')

        asyncio.run(run())

    def test_delete_returns_true(self):
        async def run():
            calls = []

            class FakeBot:
                async def delete_message(self, chat, message_id):
                    calls.append((chat, message_id))
                    return True

            message = self._message(FakeBot())

            result = await message.delete()

            assert result is True
            assert calls == [(message.chat, 1234)]

        asyncio.run(run())

    def test_delete_without_bot_raises(self):
        async def run():
            message = self._message()
            with pytest.raises(RuntimeError, match='no bot attached'):
                await message.delete()

        asyncio.run(run())

    def test_set_reaction_returns_true(self):
        async def run():
            calls = []

            class FakeBot:
                async def set_message_reaction(
                    self, chat, message_id, reaction, *, is_big=None
                ):
                    calls.append((chat, message_id, reaction, is_big))
                    return True

            message = self._message(FakeBot())

            result = await message.set_reaction(
                [{'type': 'emoji', 'emoji': '❤'}],
                is_big=True,
            )

            assert result is True
            assert calls == [
                (
                    message.chat,
                    1234,
                    [{'type': 'emoji', 'emoji': '❤'}],
                    True,
                )
            ]

        asyncio.run(run())

    def test_set_reaction_accepts_reaction_objects(self):
        async def run():
            calls = []

            class FakeBot:
                async def set_message_reaction(
                    self, chat, message_id, reaction, *, is_big=None
                ):
                    calls.append((chat, message_id, reaction, is_big))
                    return True

            message = self._message(FakeBot())
            reaction = emoji_reaction('❤')

            result = await message.set_reaction([reaction])

            assert result is True
            assert calls == [(message.chat, 1234, [reaction], None)]

        asyncio.run(run())

    def test_set_reaction_without_bot_raises(self):
        async def run():
            message = self._message()
            with pytest.raises(RuntimeError, match='no bot attached'):
                await message.set_reaction([{'type': 'emoji', 'emoji': '❤'}])

        asyncio.run(run())

    def test_send_media_group_uses_chat(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_media_group(self, chat, media, **kwargs):
                    calls.append((chat, media, kwargs))
                    return [
                        VarnaMessage(
                            {
                                'message_id': 1,
                                'date': 1600000000,
                                'chat': {'id': chat.id, 'type': 'private'},
                            },
                            bot=self,
                        )
                    ]

            message = self._message(FakeBot())
            media = [InputMediaPhoto('p1')]

            result = await message.send_media_group(media)

            assert len(result) == 1
            assert result[0].message_id == 1
            assert calls == [(message.chat, media, {})]

        asyncio.run(run())

    def test_reply_media_group_sets_reply_parameters(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_media_group(self, chat, media, **kwargs):
                    calls.append((chat, media, kwargs))
                    return []

            message = self._message(FakeBot())
            media = [InputMediaPhoto('p1')]

            await message.reply_media_group(media)

            assert calls == [
                (
                    message.chat,
                    media,
                    {'reply_parameters': {'message_id': 1234}},
                )
            ]

        asyncio.run(run())

    def test_send_media_group_without_bot_raises(self):
        async def run():
            message = self._message()
            with pytest.raises(RuntimeError, match='no bot attached'):
                await message.send_media_group([InputMediaPhoto('p1')])

        asyncio.run(run())


class TestSupportsCaption:
    @pytest.mark.parametrize(
        'key',
        [
            'photo',
            'video',
            'animation',
            'audio',
            'document',
            'voice',
            'video_note',
        ],
    )
    def test_media_types_support_caption(self, key):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                key: {},
            }
        )
        assert message.supports_caption is True

    @pytest.mark.parametrize('key', ['sticker', 'dice', 'contact', 'location'])
    def test_non_caption_types_do_not_support_caption(self, key):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                key: {},
            }
        )
        assert message.supports_caption is False

    def test_text_message_does_not_support_caption(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hi',
            }
        )
        assert message.supports_caption is False


class TestVarnaMessageEditing:
    def _text_message(self, bot=None):
        return VarnaMessage(
            {
                'message_id': 55,
                'date': 1600000000,
                'chat': {'id': 10, 'type': 'private'},
                'text': 'original',
            },
            bot=bot,
        )

    def _photo_message(self, bot=None):
        return VarnaMessage(
            {
                'message_id': 56,
                'date': 1600000000,
                'chat': {'id': 10, 'type': 'private'},
                'caption': 'old',
                'photo': [{'file_id': 'x'}],
            },
            bot=bot,
        )

    def _edit_bot(self):
        class FakeBot:
            def __init__(self):
                self.calls = []

            async def edit_message_text(
                self, chat, message_id, text, **kwargs
            ):
                self.calls.append(('text', chat, message_id, text, kwargs))
                return VarnaMessage(
                    {
                        'message_id': 99,
                        'date': 1600000000,
                        'chat': {'id': chat.id, 'type': 'private'},
                        'text': text,
                    },
                    bot=self,
                )

            async def edit_message_caption(
                self, chat, message_id, caption, **kwargs
            ):
                self.calls.append(
                    ('caption', chat, message_id, caption, kwargs)
                )
                return VarnaMessage(
                    {
                        'message_id': 99,
                        'date': 1600000000,
                        'chat': {'id': chat.id, 'type': 'private'},
                        'caption': caption,
                        'photo': [{'file_id': 'x'}],
                    },
                    bot=self,
                )

        return FakeBot()

    def test_edit_text_returns_message(self):
        async def run():
            bot = self._edit_bot()
            message = self._text_message(bot)

            result = await message.edit_text('nuevo')

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 99
            assert result.text == 'nuevo'
            assert result.bot is bot
            assert bot.calls == [
                ('text', message.chat, 55, 'nuevo', {}),
            ]

        asyncio.run(run())

    def test_edit_text_raises_for_media_message(self):
        async def run():
            message = self._photo_message(self._edit_bot())
            with pytest.raises(TypeError, match='has no text'):
                await message.edit_text('nuevo')

        asyncio.run(run())

    def test_edit_text_raises_without_bot(self):
        async def run():
            message = self._text_message()
            with pytest.raises(RuntimeError, match='no bot attached'):
                await message.edit_text('nuevo')

        asyncio.run(run())

    def test_edit_caption_returns_message(self):
        async def run():
            bot = self._edit_bot()
            message = self._photo_message(bot)

            result = await message.edit_caption('nuevo caption')

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 99
            assert result.bot is bot
            assert bot.calls == [
                ('caption', message.chat, 56, 'nuevo caption', {}),
            ]

        asyncio.run(run())

    def test_edit_caption_raises_for_text_message(self):
        async def run():
            message = self._text_message(self._edit_bot())
            with pytest.raises(TypeError, match='does not support captions'):
                await message.edit_caption('nuevo')

        asyncio.run(run())

    def test_edit_caption_raises_without_bot(self):
        async def run():
            message = self._photo_message()
            with pytest.raises(RuntimeError, match='no bot attached'):
                await message.edit_caption('nuevo')

        asyncio.run(run())


class TestVarnaMessageReplyMarkup:
    def _message(self, bot=None):
        return VarnaMessage(
            {
                'message_id': 55,
                'date': 1600000000,
                'chat': {'id': 10, 'type': 'private'},
                'text': 'original',
            },
            bot=bot,
        )

    def test_edit_reply_markup_returns_message(self):
        async def run():
            calls = []

            class FakeBot:
                async def edit_message_reply_markup(
                    self, *, chat_id, message_id, reply_markup
                ):
                    calls.append((chat_id, message_id, reply_markup))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': chat_id.id, 'type': 'private'},
                            'text': 'original',
                        },
                        bot=self,
                    )

            message = self._message(FakeBot())

            result = await message.edit_reply_markup()

            assert isinstance(result, VarnaMessage)
            assert result.message_id == 99
            assert result.bot is message.bot
            assert calls == [(message.chat, 55, None)]

        asyncio.run(run())

    def test_edit_reply_markup_accepts_keyboard(self):
        async def run():
            calls = []
            markup = InlineKeyboardMarkup(
                [[InlineKeyboardButton('A', callback_data='a')]]
            )

            class FakeBot:
                async def edit_message_reply_markup(
                    self, *, chat_id, message_id, reply_markup
                ):
                    calls.append((chat_id, message_id, reply_markup))
                    return VarnaMessage(
                        {
                            'message_id': 99,
                            'date': 1600000000,
                            'chat': {'id': chat_id.id, 'type': 'private'},
                            'text': 'original',
                        },
                        bot=self,
                    )

            message = self._message(FakeBot())

            await message.edit_reply_markup(markup)

            assert calls[0][2] is markup

        asyncio.run(run())

    def test_edit_reply_markup_without_bot_raises(self):
        async def run():
            message = self._message()
            with pytest.raises(RuntimeError, match='no bot attached'):
                await message.edit_reply_markup()

        asyncio.run(run())

    def test_send_text_passes_reply_markup(self):
        async def run():
            calls = []

            class FakeBot:
                async def send_message(self, chat, text, **kwargs):
                    calls.append((chat, text, kwargs))
                    return VarnaMessage(
                        {
                            'message_id': 999,
                            'date': 1600000000,
                            'chat': {'id': chat.id, 'type': 'private'},
                            'text': text,
                        },
                        bot=self,
                    )

            message = self._message(FakeBot())
            markup = InlineKeyboardMarkup()

            await message.send_text('hola', reply_markup=markup)

            assert calls == [(message.chat, 'hola', {'reply_markup': markup})]

        asyncio.run(run())
