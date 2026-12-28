"""Tests for bot command menu helpers (offline)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from varna.bot import VarnaBot
from varna.client import VarnaClient
from varna.models import VarnaBotCommand, VarnaBotCommandScope


class TestVarnaBotCommand:
    def test_to_dict_without_ephemeral(self):
        command = VarnaBotCommand('start', 'Start the bot')

        assert command.command == 'start'
        assert command.description == 'Start the bot'
        assert command.is_ephemeral is None
        assert command.to_dict() == {
            'command': 'start',
            'description': 'Start the bot',
        }

    def test_to_dict_with_ephemeral(self):
        command = VarnaBotCommand('help', 'Show help', is_ephemeral=True)

        assert command.to_dict() == {
            'command': 'help',
            'description': 'Show help',
            'is_ephemeral': True,
        }

    @pytest.mark.parametrize(
        'command,description',
        [
            ('', 'desc'),
            ('start', ''),
        ],
    )
    def test_requires_command_and_description(self, command, description):
        with pytest.raises(ValueError):
            VarnaBotCommand(command, description)


class TestVarnaBotCommandScope:
    @pytest.mark.parametrize(
        'scope,expected',
        [
            (VarnaBotCommandScope.default(), {'type': 'default'}),
            (
                VarnaBotCommandScope.all_private_chats(),
                {'type': 'all_private_chats'},
            ),
            (
                VarnaBotCommandScope.all_group_chats(),
                {'type': 'all_group_chats'},
            ),
            (
                VarnaBotCommandScope.all_chat_administrators(),
                {'type': 'all_chat_administrators'},
            ),
            (
                VarnaBotCommandScope.chat(-100123),
                {'type': 'chat', 'chat_id': -100123},
            ),
            (
                VarnaBotCommandScope.chat_administrators(-100123),
                {'type': 'chat_administrators', 'chat_id': -100123},
            ),
            (
                VarnaBotCommandScope.chat_member(-100123, 42),
                {'type': 'chat_member', 'chat_id': -100123, 'user_id': 42},
            ),
        ],
    )
    def test_scope_to_dict(self, scope, expected):
        assert scope.to_dict() == expected


class TestClientCommandMethods:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_set_my_commands_serializes_commands_and_scope(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.set_my_commands(
                [
                    VarnaBotCommand('start', 'Start the bot'),
                    VarnaBotCommand('help', 'Show help'),
                ],
                scope=VarnaBotCommandScope.chat(-100123),
                language_code='en',
            )

            assert result is True

            url, body, _timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/setMyCommands'
            assert json.loads(body.decode('utf-8')) == {
                'commands': [
                    {'command': 'start', 'description': 'Start the bot'},
                    {'command': 'help', 'description': 'Show help'},
                ],
                'scope': {'type': 'chat', 'chat_id': -100123},
                'language_code': 'en',
            }

        asyncio.run(run())

    def test_set_my_commands_default_scope(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            await client.set_my_commands([VarnaBotCommand('start', 'Start')])

            kwargs = client.api_request.call_args.kwargs
            assert [c.to_dict() for c in kwargs['commands']] == [
                {'command': 'start', 'description': 'Start'}
            ]
            assert kwargs['scope'] is None
            assert kwargs['language_code'] is None

        asyncio.run(run())

    def test_delete_my_commands_forwards_params(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.delete_my_commands(
                scope=VarnaBotCommandScope.chat(-100123),
                language_code='es',
            )

            assert result is True
            kwargs = client.api_request.call_args.kwargs
            assert kwargs['scope'].to_dict() == {
                'type': 'chat',
                'chat_id': -100123,
            }
            assert kwargs['language_code'] == 'es'

        asyncio.run(run())

    def test_set_my_settings_serializes_payload(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": true}')
            )

            result = await client.set_my_settings(
                supports_inline_queries=True,
                inline_query_placeholder='Search...',
                needs_inline_query_location=True,
                inline_feedback_share_denominator=10,
                can_join_groups=False,
                can_read_all_group_messages=True,
                can_connect_to_business=False,
                can_manage_bots=True,
                supports_guest_queries=False,
                supports_join_request_queries=True,
                has_topics_enabled=False,
                allows_users_to_create_topics=True,
                has_topic_sidebar=False,
                can_communicate_with_bots=True,
                callback_query_mode='auto',
            )

            assert result is True

            url, body, _timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/setMySettings'
            assert json.loads(body.decode('utf-8')) == {
                'supports_inline_queries': True,
                'inline_query_placeholder': 'Search...',
                'needs_inline_query_location': True,
                'inline_feedback_share_denominator': 10,
                'can_join_groups': False,
                'can_read_all_group_messages': True,
                'can_connect_to_business': False,
                'can_manage_bots': True,
                'supports_guest_queries': False,
                'supports_join_request_queries': True,
                'has_topics_enabled': False,
                'allows_users_to_create_topics': True,
                'has_topic_sidebar': False,
                'can_communicate_with_bots': True,
                'callback_query_mode': 'auto',
            }

        asyncio.run(run())

    def test_set_my_settings_omits_unset_fields(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            await client.set_my_settings(supports_inline_queries=False)

            kwargs = client.api_request.call_args.kwargs
            assert kwargs['supports_inline_queries'] is False
            for key in (
                'inline_query_placeholder',
                'needs_inline_query_location',
                'inline_feedback_share_denominator',
                'can_join_groups',
                'can_read_all_group_messages',
                'can_connect_to_business',
                'can_manage_bots',
                'supports_guest_queries',
                'supports_join_request_queries',
                'has_topics_enabled',
                'allows_users_to_create_topics',
                'has_topic_sidebar',
                'can_communicate_with_bots',
                'callback_query_mode',
            ):
                assert kwargs[key] is None

        asyncio.run(run())

    def test_get_my_commands_returns_result(self):
        async def run():
            client = self._client()
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': [
                        {'command': 'start', 'description': 'Start'},
                    ],
                }
            )

            result = await client.get_my_commands()

            assert result == [{'command': 'start', 'description': 'Start'}]
            assert client.api_request.call_args.kwargs == {
                'scope': None,
                'language_code': None,
            }

        asyncio.run(run())


class TestBotCommandMethods:
    def _bot(self):
        bot = VarnaBot(token='TOKEN')
        return bot

    def test_set_my_commands_delegates_to_client(self):
        async def run():
            bot = self._bot()
            bot.client.set_my_commands = AsyncMock(return_value=True)

            result = await bot.set_my_commands(
                [VarnaBotCommand('start', 'Start')],
                scope=VarnaBotCommandScope.default(),
            )

            assert result is True
            bot.client.set_my_commands.assert_awaited_once()
            args, kwargs = bot.client.set_my_commands.call_args
            assert [c.to_dict() for c in args[0]] == [
                {'command': 'start', 'description': 'Start'}
            ]
            assert kwargs['scope'].to_dict() == {'type': 'default'}

        asyncio.run(run())

    def test_set_my_settings_delegates_to_client(self):
        async def run():
            bot = self._bot()
            bot.client.set_my_settings = AsyncMock(return_value=True)

            result = await bot.set_my_settings(
                can_join_groups=True,
                callback_query_mode='inline',
            )

            assert result is True
            bot.client.set_my_settings.assert_awaited_once()
            assert bot.client.set_my_settings.call_args.kwargs == {
                'supports_inline_queries': None,
                'inline_query_placeholder': None,
                'needs_inline_query_location': None,
                'inline_feedback_share_denominator': None,
                'can_join_groups': True,
                'can_read_all_group_messages': None,
                'can_connect_to_business': None,
                'can_manage_bots': None,
                'supports_guest_queries': None,
                'supports_join_request_queries': None,
                'has_topics_enabled': None,
                'allows_users_to_create_topics': None,
                'has_topic_sidebar': None,
                'can_communicate_with_bots': None,
                'callback_query_mode': 'inline',
            }

        asyncio.run(run())

    def test_delete_my_commands_delegates_to_client(self):
        async def run():
            bot = self._bot()
            bot.client.delete_my_commands = AsyncMock(return_value=True)

            result = await bot.delete_my_commands(language_code='en')

            assert result is True
            assert bot.client.delete_my_commands.call_args.kwargs == {
                'scope': None,
                'language_code': 'en',
            }

        asyncio.run(run())

    def test_get_my_commands_delegates_to_client(self):
        async def run():
            bot = self._bot()
            bot.client.get_my_commands = AsyncMock(
                return_value=[{'command': 'start', 'description': 'Start'}]
            )

            result = await bot.get_my_commands()

            assert len(result) == 1
            assert isinstance(result[0], VarnaBotCommand)
            assert result[0].command == 'start'
            assert result[0].description == 'Start'
            assert result[0].is_ephemeral is None
            assert bot.client.get_my_commands.call_args.kwargs == {
                'scope': None,
                'language_code': None,
            }

        asyncio.run(run())
