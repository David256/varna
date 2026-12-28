"""Tests for the Telegram API object models (offline parsing)."""

import asyncio
from typing import ClassVar

import pytest

from varna.models import (
    VarnaBotFullInfo,
    VarnaCallbackQuery,
    VarnaChat,
    VarnaChatFullInfo,
    VarnaChatInviteLink,
    VarnaChatJoinRequest,
    VarnaChatMember,
    VarnaChatPhoto,
    VarnaFile,
    VarnaUpdate,
    VarnaUser,
)

FULL_USER_JSON = {
    'id': 123456789,
    'is_bot': False,
    'first_name': 'Ada',
    'last_name': 'Lovelace',
    'username': 'ada',
    'language_code': 'en',
    'is_premium': True,
    'added_to_attachment_menu': False,
}


FULL_BOT_JSON = {
    'id': 123456789,
    'is_bot': True,
    'first_name': 'Bot',
    'username': 'bot',
    'active_usernames': ['bot', 'bot2'],
    'can_join_groups': True,
    'can_read_all_group_messages': True,
    'supports_guest_queries': False,
    'supports_inline_queries': True,
    'inline_query_placeholder': 'Search…',
    'needs_inline_query_location': True,
    'can_connect_to_business': False,
    'has_main_web_app': True,
    'has_topics_enabled': True,
    'allows_users_to_create_topics': False,
    'has_topic_sidebar': True,
    'can_manage_bots': False,
    'supports_join_request_queries': True,
}


class TestVarnaUser:
    def test_parses_full_user(self):
        user = VarnaUser(FULL_USER_JSON)

        assert user.id == 123456789
        assert user.is_bot is False
        assert user.first_name == 'Ada'
        assert user.last_name == 'Lovelace'
        assert user.username == 'ada'
        assert user.language_code == 'en'
        assert user.is_premium is True
        assert user.added_to_attachment_menu is False

    def test_parses_minimal_user_with_defaults(self):
        user = VarnaUser({'id': 42, 'is_bot': True, 'first_name': 'Bot'})

        assert user.id == 42
        assert user.is_bot is True
        assert user.first_name == 'Bot'
        assert user.last_name is None
        assert user.username is None
        assert user.language_code is None
        assert user.is_premium is None
        assert user.added_to_attachment_menu is None

    def test_is_bot_defaults_to_false_when_missing(self):
        user = VarnaUser({'id': 1, 'first_name': 'Alice'})
        assert user.is_bot is False

    def test_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaUser({'first_name': 'Alice'})

    @pytest.mark.parametrize(
        'payload,expected',
        [
            (
                {'id': 1, 'first_name': 'Ada', 'last_name': 'Lovelace'},
                'Ada Lovelace',
            ),
            ({'id': 1, 'first_name': 'Ada'}, 'Ada'),
            ({'id': 1}, '1'),
        ],
    )
    def test_full_name(self, payload, expected):
        user = VarnaUser(payload)
        assert user.full_name == expected

    @pytest.mark.parametrize(
        'payload,expected',
        [
            ({'id': 1, 'first_name': 'Ada', 'username': 'ada'}, '@ada'),
            (
                {'id': 1, 'first_name': 'Ada', 'last_name': 'Lovelace'},
                'Ada Lovelace',
            ),
        ],
    )
    def test_mention(self, payload, expected):
        user = VarnaUser(payload)
        assert user.mention == expected


class TestVarnaBotFullInfo:
    def test_parses_full_bot(self):
        bot = VarnaBotFullInfo(FULL_BOT_JSON)

        # Inherited User fields.
        assert bot.id == 123456789
        assert bot.is_bot is True
        assert bot.first_name == 'Bot'
        assert bot.username == 'bot'

        # BotFullInfo-specific fields.
        assert bot.active_usernames == ['bot', 'bot2']
        assert bot.can_join_groups is True
        assert bot.can_read_all_group_messages is True
        assert bot.supports_guest_queries is False
        assert bot.supports_inline_queries is True
        assert bot.inline_query_placeholder == 'Search…'
        assert bot.needs_inline_query_location is True
        assert bot.can_connect_to_business is False
        assert bot.has_main_web_app is True
        assert bot.has_topics_enabled is True
        assert bot.allows_users_to_create_topics is False
        assert bot.has_topic_sidebar is True
        assert bot.can_manage_bots is False
        assert bot.supports_join_request_queries is True

    def test_parses_minimal_bot_with_defaults(self):
        bot = VarnaBotFullInfo({'id': 42, 'is_bot': True, 'first_name': 'Bot'})

        assert bot.id == 42
        assert bot.is_bot is True
        assert bot.first_name == 'Bot'
        assert bot.active_usernames is None
        assert bot.can_join_groups is None
        assert bot.can_read_all_group_messages is None
        assert bot.supports_guest_queries is None
        assert bot.supports_inline_queries is None
        assert bot.inline_query_placeholder is None
        assert bot.needs_inline_query_location is None
        assert bot.can_connect_to_business is None
        assert bot.has_main_web_app is None
        assert bot.has_topics_enabled is None
        assert bot.allows_users_to_create_topics is None
        assert bot.has_topic_sidebar is None
        assert bot.can_manage_bots is None
        assert bot.supports_join_request_queries is None

    def test_is_a_varna_user(self):
        bot = VarnaBotFullInfo({'id': 42, 'is_bot': True, 'first_name': 'Bot'})
        assert isinstance(bot, VarnaUser)


PRIVATE_CHAT_JSON = {
    'id': 111111,
    'type': 'private',
    'username': 'ada',
    'first_name': 'Ada',
    'last_name': 'Lovelace',
}

GROUP_CHAT_JSON = {
    'id': -100222222,
    'type': 'group',
    'title': 'Varna Devs',
}

SUPERGROUP_CHAT_JSON = {
    'id': -100333333,
    'type': 'supergroup',
    'title': 'Varna Community',
    'is_forum': True,
}

CHANNEL_CHAT_JSON = {
    'id': -100444444,
    'type': 'channel',
    'title': 'Varna News',
    'username': 'varnanews',
}


class TestVarnaChat:
    def test_parses_private_chat(self):
        chat = VarnaChat(PRIVATE_CHAT_JSON)

        assert chat.id == 111111
        assert chat.type == 'private'
        assert chat.username == 'ada'
        assert chat.first_name == 'Ada'
        assert chat.last_name == 'Lovelace'
        assert chat.title is None
        assert chat.is_forum is None

    def test_parses_supergroup_chat(self):
        chat = VarnaChat(SUPERGROUP_CHAT_JSON)

        assert chat.id == -100333333
        assert chat.type == 'supergroup'
        assert chat.title == 'Varna Community'
        assert chat.is_forum is True

    def test_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaChat({'type': 'private'})

    def test_type_is_required(self):
        with pytest.raises(KeyError):
            VarnaChat({'id': 1})

    @pytest.mark.parametrize(
        'payload,expected',
        [
            (PRIVATE_CHAT_JSON, True),
            (GROUP_CHAT_JSON, False),
            (SUPERGROUP_CHAT_JSON, False),
            (CHANNEL_CHAT_JSON, False),
        ],
    )
    def test_is_private(self, payload, expected):
        assert VarnaChat(payload).is_private is expected

    @pytest.mark.parametrize(
        'payload,expected',
        [
            (PRIVATE_CHAT_JSON, False),
            (GROUP_CHAT_JSON, True),
            (SUPERGROUP_CHAT_JSON, False),
            (CHANNEL_CHAT_JSON, False),
        ],
    )
    def test_is_group(self, payload, expected):
        assert VarnaChat(payload).is_group is expected

    @pytest.mark.parametrize(
        'payload,expected',
        [
            (PRIVATE_CHAT_JSON, False),
            (GROUP_CHAT_JSON, False),
            (SUPERGROUP_CHAT_JSON, True),
            (CHANNEL_CHAT_JSON, False),
        ],
    )
    def test_is_supergroup(self, payload, expected):
        assert VarnaChat(payload).is_supergroup is expected

    @pytest.mark.parametrize(
        'payload,expected',
        [
            (PRIVATE_CHAT_JSON, False),
            (GROUP_CHAT_JSON, False),
            (SUPERGROUP_CHAT_JSON, False),
            (CHANNEL_CHAT_JSON, True),
        ],
    )
    def test_is_channel(self, payload, expected):
        assert VarnaChat(payload).is_channel is expected

    @pytest.mark.parametrize(
        'payload,expected',
        [
            (PRIVATE_CHAT_JSON, 'Ada Lovelace'),
            (GROUP_CHAT_JSON, 'Varna Devs'),
            ({'id': 1, 'type': 'private'}, '1'),
        ],
    )
    def test_full_name(self, payload, expected):
        assert VarnaChat(payload).full_name == expected


class TestVarnaChatFullInfo:
    def test_extends_chat_and_parses_extra_fields(self):
        info = VarnaChatFullInfo(
            {
                'id': -100,
                'type': 'supergroup',
                'title': 'Devs',
                'accent_color_id': 5,
                'max_reaction_count': 11,
                'bio': 'We build things',
                'has_visible_history': True,
                'personal_chat': {'id': 9, 'type': 'private'},
                'photo': {
                    'small_file_id': 'small',
                    'small_file_unique_id': 'small-u',
                    'big_file_id': 'big',
                    'big_file_unique_id': 'big-u',
                },
            }
        )

        assert isinstance(info, VarnaChat)
        assert info.id == -100
        assert info.title == 'Devs'
        assert info.accent_color_id == 5
        assert info.max_reaction_count == 11
        assert info.bio == 'We build things'
        assert info.has_visible_history is True
        assert isinstance(info.personal_chat, VarnaChat)
        assert info.personal_chat.id == 9
        assert isinstance(info.photo, VarnaChatPhoto)
        assert info.photo.small_file_id == 'small'
        assert info.photo.big_file_id == 'big'

    def test_absent_optional_fields_default_to_none(self):
        info = VarnaChatFullInfo({'id': -100, 'type': 'supergroup'})

        assert info.accent_color_id is None
        assert info.max_reaction_count is None
        assert info.personal_chat is None
        assert info.photo is None
        assert info.has_visible_history is False
        assert info.join_by_request is False


class TestVarnaChatPhoto:
    CHAT_PHOTO_JSON: ClassVar[dict[str, str]] = {
        'small_file_id': 'small-id',
        'small_file_unique_id': 'small-u',
        'big_file_id': 'big-id',
        'big_file_unique_id': 'big-u',
    }

    def test_parses_fields(self):
        photo = VarnaChatPhoto(self.CHAT_PHOTO_JSON)

        assert photo.small_file_id == 'small-id'
        assert photo.small_file_unique_id == 'small-u'
        assert photo.big_file_id == 'big-id'
        assert photo.big_file_unique_id == 'big-u'

    def test_file_ids_are_required(self):
        for missing in (
            'small_file_id',
            'small_file_unique_id',
            'big_file_id',
            'big_file_unique_id',
        ):
            payload = dict(self.CHAT_PHOTO_JSON)
            del payload[missing]
            with pytest.raises(KeyError):
                VarnaChatPhoto(payload)

    def test_download_small_returns_bytes(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'photos/small.jpg',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    assert file_path == 'photos/small.jpg'
                    return b'SMALL'

            bot = FakeBot()
            photo = VarnaChatPhoto(self.CHAT_PHOTO_JSON, bot=bot)

            assert await photo.download_small() == b'SMALL'

        asyncio.run(run())

    def test_download_big_returns_bytes(self):
        async def run():
            class FakeBot:
                async def get_file(self, file_id):
                    return VarnaFile(
                        {
                            'file_id': file_id,
                            'file_unique_id': 'u',
                            'file_path': 'photos/big.jpg',
                        },
                        bot=self,
                    )

                async def download_file(self, file_path):
                    assert file_path == 'photos/big.jpg'
                    return b'BIG'

            bot = FakeBot()
            photo = VarnaChatPhoto(self.CHAT_PHOTO_JSON, bot=bot)

            assert await photo.download_big() == b'BIG'

        asyncio.run(run())

    def test_get_file_without_bot_raises(self):
        async def run():
            photo = VarnaChatPhoto(self.CHAT_PHOTO_JSON)

            with pytest.raises(RuntimeError, match='no bot'):
                await photo.get_small_file()

        asyncio.run(run())


class TestVarnaUpdate:
    def test_parses_message(self):
        update = VarnaUpdate(
            {
                'update_id': 7,
                'message': {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hi',
                },
            }
        )

        assert update.update_id == 7
        assert update.message is not None
        assert update.message.text == 'hi'
        assert update.edited_message is None
        assert update.channel_post is None
        assert update.messages() == [update.message]

    def test_parses_edited_message_and_channel_post(self):
        update = VarnaUpdate(
            {
                'update_id': 8,
                'edited_message': {
                    'message_id': 2,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'edited',
                },
                'channel_post': {
                    'message_id': 3,
                    'date': 1600000000,
                    'chat': {'id': -100, 'type': 'channel', 'title': 'News'},
                    'text': 'post',
                },
            }
        )

        assert update.message is None
        assert len(update.messages()) == 2
        assert [m.text for m in update.messages()] == ['edited', 'post']

    def test_update_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaUpdate({})

    def test_no_messages(self):
        update = VarnaUpdate({'update_id': 9})
        assert update.messages() == []

    def test_bot_is_passed_to_messages(self):
        bot = object()
        update = VarnaUpdate(
            {
                'update_id': 10,
                'message': {
                    'message_id': 1,
                    'date': 1600000000,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hi',
                },
            },
            bot=bot,
        )

        assert update.message.bot is bot

    def test_parses_callback_query(self):
        update = VarnaUpdate(
            {
                'update_id': 11,
                'callback_query': {
                    'id': 'cb1',
                    'from': {'id': 1, 'first_name': 'X'},
                    'chat_instance': 'c',
                    'data': 'go',
                },
            }
        )

        assert update.callback_query is not None
        assert update.callback_query.id == 'cb1'
        assert update.callback_query.data == 'go'
        assert update.messages() == []

    def test_parses_chat_join_request(self):
        update = VarnaUpdate(
            {
                'update_id': 12,
                'chat_join_request': {
                    'chat': {
                        'id': -100123,
                        'type': 'supergroup',
                        'title': 'Devs',
                    },
                    'from': {'id': 42, 'first_name': 'Ada'},
                    'user_chat_id': 999,
                    'date': 1600000000,
                },
            }
        )

        assert update.chat_join_request is not None
        assert update.chat_join_request.chat.id == -100123
        assert update.chat_join_request.from_user.id == 42
        assert update.chat_join_request.user_chat_id == 999
        assert update.messages() == []


class TestVarnaCallbackQuery:
    def test_parses_full_callback_query(self):
        callback_query = VarnaCallbackQuery(
            {
                'id': 'cb1',
                'from': {'id': 42, 'is_bot': False, 'first_name': 'Ada'},
                'chat_instance': 'abc',
                'data': 'menu:settings',
                'message': {
                    'message_id': 55,
                    'date': 1600000000,
                    'chat': {'id': 42, 'type': 'private'},
                    'text': 'Choose:',
                },
            }
        )

        assert callback_query.id == 'cb1'
        assert callback_query.from_user.id == 42
        assert callback_query.chat_instance == 'abc'
        assert callback_query.data == 'menu:settings'
        assert callback_query.message is not None
        assert callback_query.message.message_id == 55
        assert callback_query.inline_message_id is None
        assert callback_query.game_short_name is None

    def test_parses_minimal_callback_query(self):
        callback_query = VarnaCallbackQuery(
            {
                'id': '1',
                'from': {'id': 2, 'first_name': 'X'},
                'chat_instance': 'c',
            }
        )

        assert callback_query.data is None
        assert callback_query.message is None

    def test_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaCallbackQuery(
                {'from': {'id': 1, 'first_name': 'X'}, 'chat_instance': 'c'}
            )

    def test_from_user_is_required(self):
        with pytest.raises(KeyError):
            VarnaCallbackQuery({'id': '1', 'chat_instance': 'c'})

    def test_answer_calls_bot(self):
        async def run():
            calls = []

            class FakeBot:
                async def answer_callback_query(self, **kwargs):
                    calls.append(kwargs)
                    return True

            callback_query = VarnaCallbackQuery(
                {
                    'id': 'cb1',
                    'from': {'id': 2, 'first_name': 'X'},
                    'chat_instance': 'c',
                },
                bot=FakeBot(),
            )

            result = await callback_query.answer('OK', show_alert=True)

            assert result is True
            assert calls == [
                {
                    'callback_query_id': 'cb1',
                    'text': 'OK',
                    'show_alert': True,
                    'url': None,
                    'cache_time': None,
                }
            ]

        asyncio.run(run())

    def test_answer_without_bot_raises(self):
        async def run():
            callback_query = VarnaCallbackQuery(
                {
                    'id': 'cb1',
                    'from': {'id': 2, 'first_name': 'X'},
                    'chat_instance': 'c',
                }
            )

            with pytest.raises(RuntimeError, match='no bot'):
                await callback_query.answer('OK')

        asyncio.run(run())

    def test_show_notification_calls_answer_without_alert(self):
        async def run():
            calls = []

            class FakeBot:
                async def answer_callback_query(self, **kwargs):
                    calls.append(kwargs)
                    return True

            callback_query = VarnaCallbackQuery(
                {
                    'id': 'cb1',
                    'from': {'id': 2, 'first_name': 'X'},
                    'chat_instance': 'c',
                },
                bot=FakeBot(),
            )

            result = await callback_query.show_notification('saved')

            assert result is True
            assert calls == [
                {
                    'callback_query_id': 'cb1',
                    'text': 'saved',
                    'show_alert': False,
                    'url': None,
                    'cache_time': None,
                }
            ]

        asyncio.run(run())

    def test_show_popup_calls_answer_with_alert(self):
        async def run():
            calls = []

            class FakeBot:
                async def answer_callback_query(self, **kwargs):
                    calls.append(kwargs)
                    return True

            callback_query = VarnaCallbackQuery(
                {
                    'id': 'cb1',
                    'from': {'id': 2, 'first_name': 'X'},
                    'chat_instance': 'c',
                },
                bot=FakeBot(),
            )

            result = await callback_query.show_popup('oops')

            assert result is True
            assert calls == [
                {
                    'callback_query_id': 'cb1',
                    'text': 'oops',
                    'show_alert': True,
                    'url': None,
                    'cache_time': None,
                }
            ]

        asyncio.run(run())

    def test_open_url_calls_answer_with_url(self):
        async def run():
            calls = []

            class FakeBot:
                async def answer_callback_query(self, **kwargs):
                    calls.append(kwargs)
                    return True

            callback_query = VarnaCallbackQuery(
                {
                    'id': 'cb1',
                    'from': {'id': 2, 'first_name': 'X'},
                    'chat_instance': 'c',
                },
                bot=FakeBot(),
            )

            result = await callback_query.open_url('https://example.com')

            assert result is True
            assert calls == [
                {
                    'callback_query_id': 'cb1',
                    'text': None,
                    'show_alert': False,
                    'url': 'https://example.com',
                    'cache_time': None,
                }
            ]

        asyncio.run(run())

    def test_remove_edits_reply_markup(self):
        async def run():
            calls = []

            class FakeBot:
                async def edit_message_reply_markup(self, **kwargs):
                    calls.append(kwargs)
                    return {
                        'message_id': 55,
                        'date': 1600000000,
                        'chat': {'id': 42, 'type': 'private'},
                        'text': 'Choose:',
                    }

            callback_query = VarnaCallbackQuery(
                {
                    'id': 'cb1',
                    'from': {'id': 42, 'first_name': 'Ada'},
                    'chat_instance': 'abc',
                    'data': 'go',
                    'message': {
                        'message_id': 55,
                        'date': 1600000000,
                        'chat': {'id': 42, 'type': 'private'},
                        'text': 'Choose:',
                    },
                },
                bot=FakeBot(),
            )

            result = await callback_query.remove()

            assert result is True
            assert calls == [
                {
                    'chat_id': callback_query.message.chat,
                    'message_id': 55,
                    'reply_markup': None,
                }
            ]

        asyncio.run(run())

    def test_remove_without_message_raises(self):
        async def run():
            callback_query = VarnaCallbackQuery(
                {
                    'id': 'cb1',
                    'from': {'id': 2, 'first_name': 'X'},
                    'chat_instance': 'c',
                }
            )

            with pytest.raises(RuntimeError, match='no message'):
                await callback_query.remove()

        asyncio.run(run())


class TestVarnaChatJoinRequest:
    def test_parses_full_chat_join_request(self):
        chat_join_request = VarnaChatJoinRequest(
            {
                'chat': {'id': -100123, 'type': 'supergroup', 'title': 'Devs'},
                'from': {'id': 42, 'is_bot': False, 'first_name': 'Ada'},
                'user_chat_id': 999,
                'date': 1600000000,
                'bio': 'hello',
                'invite_link': {
                    'invite_link': 'https://t.me/+abc',
                    'creator': {'id': 1, 'first_name': 'Admin'},
                    'creates_join_request': True,
                    'is_primary': True,
                    'is_revoked': False,
                },
            }
        )

        assert chat_join_request.chat.id == -100123
        assert chat_join_request.chat.title == 'Devs'
        assert chat_join_request.from_user.id == 42
        assert chat_join_request.user_chat_id == 999
        assert chat_join_request.date == 1600000000
        assert chat_join_request.bio == 'hello'
        assert chat_join_request.invite_link == {
            'invite_link': 'https://t.me/+abc',
            'creator': {'id': 1, 'first_name': 'Admin'},
            'creates_join_request': True,
            'is_primary': True,
            'is_revoked': False,
        }

    def test_parses_minimal_chat_join_request(self):
        chat_join_request = VarnaChatJoinRequest(
            {
                'chat': {'id': -100123, 'type': 'group', 'title': 'Devs'},
                'from': {'id': 42, 'first_name': 'Ada'},
                'user_chat_id': 999,
                'date': 1600000000,
            }
        )

        assert chat_join_request.bio is None
        assert chat_join_request.invite_link is None

    def test_chat_is_required(self):
        with pytest.raises(KeyError):
            VarnaChatJoinRequest(
                {
                    'from': {'id': 42, 'first_name': 'Ada'},
                    'user_chat_id': 999,
                    'date': 1600000000,
                }
            )

    def test_from_user_is_required(self):
        with pytest.raises(KeyError):
            VarnaChatJoinRequest(
                {
                    'chat': {'id': -100123, 'type': 'group', 'title': 'Devs'},
                    'user_chat_id': 999,
                    'date': 1600000000,
                }
            )

    def test_user_chat_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaChatJoinRequest(
                {
                    'chat': {'id': -100123, 'type': 'group', 'title': 'Devs'},
                    'from': {'id': 42, 'first_name': 'Ada'},
                    'date': 1600000000,
                }
            )

    def test_approve_calls_bot(self):
        async def run():
            calls = []

            class FakeBot:
                async def approve_chat_join_request(self, chat, user):
                    calls.append((chat, user))
                    return True

            chat_join_request = VarnaChatJoinRequest(
                {
                    'chat': {'id': -100123, 'type': 'group', 'title': 'Devs'},
                    'from': {'id': 42, 'first_name': 'Ada'},
                    'user_chat_id': 999,
                    'date': 1600000000,
                },
                bot=FakeBot(),
            )

            result = await chat_join_request.approve()

            assert result is True
            assert calls == [
                (chat_join_request.chat, chat_join_request.from_user)
            ]

        asyncio.run(run())

    def test_decline_calls_bot(self):
        async def run():
            calls = []

            class FakeBot:
                async def decline_chat_join_request(self, chat, user):
                    calls.append((chat, user))
                    return True

            chat_join_request = VarnaChatJoinRequest(
                {
                    'chat': {'id': -100123, 'type': 'group', 'title': 'Devs'},
                    'from': {'id': 42, 'first_name': 'Ada'},
                    'user_chat_id': 999,
                    'date': 1600000000,
                },
                bot=FakeBot(),
            )

            result = await chat_join_request.decline()

            assert result is True
            assert calls == [
                (chat_join_request.chat, chat_join_request.from_user)
            ]

        asyncio.run(run())

    def test_approve_without_bot_raises(self):
        async def run():
            chat_join_request = VarnaChatJoinRequest(
                {
                    'chat': {'id': -100123, 'type': 'group', 'title': 'Devs'},
                    'from': {'id': 42, 'first_name': 'Ada'},
                    'user_chat_id': 999,
                    'date': 1600000000,
                }
            )

            with pytest.raises(RuntimeError, match='no bot'):
                await chat_join_request.approve()

        asyncio.run(run())

    def test_decline_without_bot_raises(self):
        async def run():
            chat_join_request = VarnaChatJoinRequest(
                {
                    'chat': {'id': -100123, 'type': 'group', 'title': 'Devs'},
                    'from': {'id': 42, 'first_name': 'Ada'},
                    'user_chat_id': 999,
                    'date': 1600000000,
                }
            )

            with pytest.raises(RuntimeError, match='no bot'):
                await chat_join_request.decline()

        asyncio.run(run())


class TestVarnaChatInviteLink:
    def test_parses_full_chat_invite_link(self):
        invite_link = VarnaChatInviteLink(
            {
                'invite_link': 'https://t.me/+abc',
                'creator': {'id': 1, 'first_name': 'Admin'},
                'creates_join_request': True,
                'is_primary': True,
                'is_revoked': False,
                'name': 'VIP',
                'expire_date': 1700000000,
                'member_limit': 100,
                'pending_join_request_count': 3,
                'subscription_period': 30,
                'subscription_price': 100,
                'description': 'Members only',
            }
        )

        assert invite_link.invite_link == 'https://t.me/+abc'
        assert invite_link.creator.id == 1
        assert invite_link.creates_join_request is True
        assert invite_link.is_primary is True
        assert invite_link.is_revoked is False
        assert invite_link.name == 'VIP'
        assert invite_link.expire_date == 1700000000
        assert invite_link.member_limit == 100
        assert invite_link.pending_join_request_count == 3
        assert invite_link.subscription_period == 30
        assert invite_link.subscription_price == 100
        assert invite_link.description == 'Members only'

    def test_parses_minimal_chat_invite_link(self):
        invite_link = VarnaChatInviteLink(
            {
                'invite_link': 'https://t.me/+abc',
                'creator': {'id': 1, 'first_name': 'Admin'},
                'creates_join_request': False,
                'is_primary': False,
                'is_revoked': False,
            }
        )

        assert invite_link.name is None
        assert invite_link.expire_date is None
        assert invite_link.member_limit is None
        assert invite_link.pending_join_request_count is None

    def test_invite_link_is_required(self):
        with pytest.raises(KeyError):
            VarnaChatInviteLink(
                {
                    'creator': {'id': 1, 'first_name': 'Admin'},
                    'creates_join_request': False,
                    'is_primary': False,
                    'is_revoked': False,
                }
            )

    def test_creator_is_required(self):
        with pytest.raises(KeyError):
            VarnaChatInviteLink(
                {
                    'invite_link': 'https://t.me/+abc',
                    'creates_join_request': False,
                    'is_primary': False,
                    'is_revoked': False,
                }
            )


class TestVarnaChatMember:
    def test_parses_administrator(self):
        member = VarnaChatMember(
            {
                'status': 'administrator',
                'user': {'id': 42, 'first_name': 'Ada'},
                'is_anonymous': False,
                'can_be_edited': True,
                'can_manage_chat': True,
                'can_delete_messages': True,
                'can_manage_video_chats': False,
                'can_restrict_members': True,
                'can_promote_members': False,
                'can_change_info': True,
                'can_invite_users': True,
                'can_post_stories': False,
                'can_edit_stories': False,
                'can_delete_stories': False,
                'can_post_messages': False,
                'can_edit_messages': False,
                'can_pin_messages': True,
                'can_manage_topics': True,
                'can_send_welcome_messages': True,
                'custom_title': 'Moderator',
            }
        )

        assert member.status == 'administrator'
        assert member.user.id == 42
        assert member.user.first_name == 'Ada'
        assert member.is_anonymous is False
        assert member.can_be_edited is True
        assert member.can_manage_chat is True
        assert member.can_delete_messages is True
        assert member.can_manage_video_chats is False
        assert member.can_restrict_members is True
        assert member.can_promote_members is False
        assert member.can_change_info is True
        assert member.can_invite_users is True
        assert member.can_post_stories is False
        assert member.can_edit_stories is False
        assert member.can_delete_stories is False
        assert member.can_post_messages is False
        assert member.can_edit_messages is False
        assert member.can_pin_messages is True
        assert member.can_manage_topics is True
        assert member.can_send_welcome_messages is True
        assert member.custom_title == 'Moderator'
        assert member.is_administrator is True
        assert member.is_creator is False

    def test_parses_restricted_member(self):
        member = VarnaChatMember(
            {
                'status': 'restricted',
                'user': {'id': 42, 'first_name': 'Ada'},
                'is_member': True,
                'can_send_messages': True,
                'can_send_audios': False,
                'can_send_documents': False,
                'can_send_photos': True,
                'can_send_videos': False,
                'can_send_video_notes': False,
                'can_send_voice_notes': False,
                'can_send_polls': False,
                'can_send_other_messages': False,
                'can_add_web_page_previews': False,
                'can_react_to_messages': True,
                'can_edit_tag': False,
                'can_change_info': False,
                'can_invite_users': False,
                'can_pin_messages': False,
                'can_manage_topics': False,
                'until_date': 1600000000,
            }
        )

        assert member.status == 'restricted'
        assert member.is_member is True
        assert member.can_send_messages is True
        assert member.can_send_photos is True
        assert member.can_react_to_messages is True
        assert member.until_date == 1600000000
        assert member.is_restricted is True
        assert member.is_regular_member is False

    def test_parses_minimal_member_with_defaults(self):
        member = VarnaChatMember(
            {
                'status': 'member',
                'user': {'id': 42, 'first_name': 'Ada'},
            }
        )

        assert member.status == 'member'
        assert member.user.id == 42
        assert member.tag is None
        assert member.custom_title is None
        assert member.until_date is None
        assert member.can_manage_chat is False
        assert member.can_send_messages is False
        assert member.is_regular_member is True

    def test_status_is_required(self):
        with pytest.raises(KeyError):
            VarnaChatMember({'user': {'id': 42, 'first_name': 'Ada'}})

    def test_user_is_required(self):
        with pytest.raises(KeyError):
            VarnaChatMember({'status': 'member'})

    @pytest.mark.parametrize(
        'status,attr,expected',
        [
            ('creator', 'is_creator', True),
            ('administrator', 'is_administrator', True),
            ('member', 'is_regular_member', True),
            ('restricted', 'is_restricted', True),
            ('left', 'is_left', True),
            ('kicked', 'is_kicked', True),
        ],
    )
    def test_status_helpers(self, status, attr, expected):
        member = VarnaChatMember(
            {'status': status, 'user': {'id': 42, 'first_name': 'Ada'}}
        )
        assert getattr(member, attr) is expected

    def test_str_uses_user_full_name(self):
        member = VarnaChatMember(
            {
                'status': 'member',
                'user': {
                    'id': 42,
                    'first_name': 'Ada',
                    'last_name': 'Lovelace',
                },
            }
        )
        assert str(member) == 'Ada Lovelace'


class TestVarnaUserChatMember:
    def test_get_chat_member_calls_bot(self):
        async def run():
            calls = []

            class FakeBot:
                async def get_chat_member(self, chat_id, user_id):
                    calls.append((chat_id, user_id))
                    return VarnaChatMember(
                        {
                            'status': 'administrator',
                            'user': {'id': 42, 'first_name': 'Ada'},
                        }
                    )

            user = VarnaUser(
                {'id': 42, 'first_name': 'Ada'},
                bot=FakeBot(),
            )

            member = await user.get_chat_member(-100)

            assert isinstance(member, VarnaChatMember)
            assert member.is_administrator is True
            assert calls == [(-100, 42)]

        asyncio.run(run())

    def test_get_chat_member_without_bot_raises(self):
        async def run():
            user = VarnaUser({'id': 42, 'first_name': 'Ada'})

            with pytest.raises(RuntimeError, match='no bot'):
                await user.get_chat_member(-100)

        asyncio.run(run())

    @pytest.mark.parametrize(
        'status,method_name',
        [
            ('creator', 'is_creator'),
            ('administrator', 'is_admin'),
            ('administrator', 'is_administrator'),
            ('member', 'is_member'),
            ('restricted', 'is_restricted'),
            ('left', 'is_left'),
            ('kicked', 'is_banned'),
        ],
    )
    def test_status_helpers(self, status, method_name):
        async def run():
            class FakeBot:
                async def get_chat_member(self, chat_id, user_id):
                    return VarnaChatMember(
                        {
                            'status': status,
                            'user': {'id': 42, 'first_name': 'Ada'},
                        }
                    )

            user = VarnaUser(
                {'id': 42, 'first_name': 'Ada'},
                bot=FakeBot(),
            )

            method = getattr(user, method_name)
            assert await method(-100) is True

        asyncio.run(run())

    def test_message_from_user_has_bot(self):
        bot = object()
        update = VarnaUpdate(
            {
                'update_id': 1,
                'message': {
                    'message_id': 1,
                    'date': 1,
                    'chat': {'id': 1, 'type': 'private'},
                    'from': {'id': 42, 'first_name': 'Ada'},
                    'text': 'hi',
                },
            },
            bot=bot,
        )

        assert update.message.from_user.bot is bot
