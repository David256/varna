"""Tests for VarnaBot listener registration and dispatch (offline)."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from varna.bot import VarnaBot
from varna.client import VarnaClient
from varna.event import EventHandler, EventType
from varna.filters import FilterForCommand
from varna.models import (
    InputMediaPhoto,
    VarnaChat,
    VarnaChatFullInfo,
    VarnaChatInviteLink,
    VarnaChatMember,
    VarnaChatPhoto,
    VarnaMessage,
    emoji_reaction,
)


def make_message(text=None, **extra):
    data = {'message_id': 1, 'date': 1, 'chat': {'id': 1, 'type': 'private'}}
    if text is not None:
        data['text'] = text
    data.update(extra)
    return VarnaMessage(data)


class TestVarnaBotInit:
    def test_creates_client_from_token(self):
        bot = VarnaBot(token='TOKEN')
        assert isinstance(bot.client, VarnaClient)
        assert bot.client.token == 'TOKEN'

    def test_accepts_existing_client(self):
        client = VarnaClient('OTHER')
        bot = VarnaBot(client=client)
        assert bot.client is client

    def test_requires_token_or_client(self):
        with pytest.raises(ValueError, match='token or a client'):
            VarnaBot()

    def test_registers_listeners_from_constructor(self):
        class Listener:
            def __init__(self, varna):
                self.varna = varna

            @EventHandler(EventType.TEXT)
            async def on_text(self, message):
                pass

        bot = VarnaBot(token='TOKEN', listeners=[Listener])

        assert bot.listener_classes == [Listener]
        assert any(
            'on_text' in key
            for key in bot.event_listener.listeners[EventType.TEXT]
        )

    def test_registers_single_handler_method(self):
        async def on_text(message):
            pass

        bot = VarnaBot(token='TOKEN')
        bot.event_listener.register_handler(on_text, EventType.TEXT)

        assert (
            bot.event_listener.listeners[EventType.TEXT]['on_text'] is on_text
        )

    def test_registers_single_handler_for_multiple_events(self):
        async def on_media(message):
            pass

        bot = VarnaBot(token='TOKEN')
        bot.event_listener.register_handler(
            on_media,
            EventType.PHOTO,
            EventType.DOCUMENT,
        )

        assert (
            bot.event_listener.listeners[EventType.PHOTO]['on_media']
            is on_media
        )
        assert (
            bot.event_listener.listeners[EventType.DOCUMENT]['on_media']
            is on_media
        )


class TestDispatch:
    def test_text_listener_receives_text(self):
        async def main():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.TEXT)
                async def on_text(self, message):
                    received.append(message.text)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_message(make_message('hola'))

            assert received == ['hola']

        asyncio.run(main())

    def test_command_filter_dispatches_matching_command(self):
        async def main():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.COMMAND)
                @FilterForCommand(command='start', alias=['iniciar'])
                async def on_start(self, message):
                    received.append(message.command.command)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_message(make_message('/start hola'))

            assert received == ['start']

        asyncio.run(main())

    def test_command_filter_matches_alias(self):
        async def main():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.COMMAND)
                @FilterForCommand(command='start', alias=['iniciar'])
                async def on_start(self, message):
                    received.append(message.command.command)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_message(make_message('/iniciar'))

            assert received == ['iniciar']

        asyncio.run(main())

    def test_command_filter_ignores_non_matching(self):
        async def main():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.COMMAND)
                @FilterForCommand(command='start')
                async def on_start(self, message):
                    received.append(message.command.command)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_message(make_message('/help'))

            assert received == []

        asyncio.run(main())

    def test_command_not_dispatched_as_text(self):
        async def main():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.TEXT)
                async def on_text(self, message):
                    received.append(message.text)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_message(make_message('/start'))

            assert received == []

        asyncio.run(main())


class TestEventTypes:
    @pytest.mark.parametrize(
        'message,expected',
        [
            (make_message('/start'), [EventType.MESSAGE, EventType.COMMAND]),
            (make_message('hola'), [EventType.MESSAGE, EventType.TEXT]),
            (make_message('#hola'), [EventType.MESSAGE, EventType.HASHTAG]),
            (
                make_message(photo=[{'file_id': 'x'}]),
                [EventType.MESSAGE, EventType.PHOTO],
            ),
            (
                make_message(
                    video={
                        'file_id': 'x',
                        'file_unique_id': 'u',
                        'width': 1280,
                        'height': 720,
                        'duration': 10,
                    }
                ),
                [EventType.MESSAGE, EventType.VIDEO],
            ),
            (
                make_message(
                    video_note={
                        'file_id': 'x',
                        'file_unique_id': 'u',
                        'length': 10,
                        'duration': 5,
                    }
                ),
                [EventType.MESSAGE, EventType.VIDEO_NOTE],
            ),
            (
                make_message(
                    animation={
                        'file_id': 'x',
                        'file_unique_id': 'u',
                        'width': 640,
                        'height': 360,
                        'duration': 3,
                    }
                ),
                [EventType.MESSAGE, EventType.ANIMATION],
            ),
            (
                make_message(
                    audio={
                        'file_id': 'x',
                        'file_unique_id': 'u',
                        'duration': 3,
                    }
                ),
                [EventType.MESSAGE, EventType.AUDIO],
            ),
            (
                make_message(
                    voice={
                        'file_id': 'x',
                        'file_unique_id': 'u',
                        'duration': 5,
                    }
                ),
                [EventType.MESSAGE, EventType.VOICE],
            ),
            (
                make_message(
                    sticker={
                        'file_id': 'x',
                        'file_unique_id': 'u',
                        'type': 'regular',
                        'width': 512,
                        'height': 512,
                        'is_animated': False,
                        'is_video': False,
                    }
                ),
                [EventType.MESSAGE, EventType.STICKER],
            ),
            (
                make_message(dice={'emoji': '🎲'}),
                [EventType.MESSAGE, EventType.DICE],
            ),
            (
                make_message(new_chat_members=[{'id': 1}]),
                [EventType.MESSAGE, EventType.NEW_CHAT_MEMBERS],
            ),
        ],
    )
    def test_event_types_for(self, message, expected):
        bot = VarnaBot(token='TOKEN')
        assert bot._event_types_for(message) == expected

    def test_no_content_returns_no_events(self):
        bot = VarnaBot(token='TOKEN')
        assert bot._event_types_for(make_message()) == [EventType.MESSAGE]


class TestProcessUpdate:
    def test_dispatches_update_message(self):
        async def main():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.TEXT)
                async def on_text(self, message):
                    received.append(message.text)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_update(
                {
                    'update_id': 1,
                    'message': {
                        'message_id': 1,
                        'date': 1,
                        'chat': {'id': 1, 'type': 'private'},
                        'text': 'hi',
                    },
                }
            )

            assert received == ['hi']

        asyncio.run(main())

    def test_dispatches_callback_query(self):
        async def main():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.CALLBACK_QUERY)
                async def on_callback_query(self, callback_query):
                    received.append(callback_query.data)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_update(
                {
                    'update_id': 2,
                    'callback_query': {
                        'id': 'cb1',
                        'from': {'id': 1, 'first_name': 'X'},
                        'chat_instance': 'c',
                        'data': 'go',
                    },
                }
            )

            assert received == ['go']

        asyncio.run(main())

    def test_dispatches_chat_join_request(self):
        async def main():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.CHAT_JOIN_REQUEST)
                async def on_chat_join_request(self, chat_join_request):
                    received.append(chat_join_request.from_user.id)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_update(
                {
                    'update_id': 3,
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

            assert received == [42]

        asyncio.run(main())


class TestRun:
    def test_run_polls_and_advances_offset(self):
        async def main():
            received = []
            processed = asyncio.Event()

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.TEXT)
                async def on_text(self, message):
                    received.append(message.text)
                    processed.set()

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            class FakeClient:
                def __init__(self):
                    self.calls = []

                async def get_updates(self, **kwargs):
                    self.calls.append(kwargs)
                    if len(self.calls) == 1:
                        return [
                            {
                                'update_id': 1,
                                'message': {
                                    'message_id': 1,
                                    'date': 1,
                                    'chat': {'id': 1, 'type': 'private'},
                                    'text': 'hi',
                                },
                            }
                        ]
                    await asyncio.Event().wait()
                    return []

            bot.client = FakeClient()

            task = asyncio.create_task(bot.run(timeout=0))
            await asyncio.wait_for(processed.wait(), timeout=2)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task

            assert received == ['hi']
            assert bot.client.calls[0]['offset'] is None
            assert bot.client.calls[1]['offset'] == 2

        asyncio.run(main())

    def test_run_drop_pending_updates_starts_after_backlog(self):
        async def main():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.TEXT)
                async def on_text(self, message):
                    received.append(message.text)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            class FakeClient:
                def __init__(self):
                    self.calls = []

                async def get_updates(self, **kwargs):
                    self.calls.append(kwargs)
                    if kwargs.get('offset') == -1:
                        # Stale backlog from a previous run; must be dropped.
                        return [
                            {
                                'update_id': 7,
                                'message': {
                                    'message_id': 7,
                                    'date': 1,
                                    'chat': {'id': 1, 'type': 'private'},
                                    'text': 'stale',
                                },
                            }
                        ]
                    if len(self.calls) == 2:
                        return [
                            {
                                'update_id': 8,
                                'message': {
                                    'message_id': 8,
                                    'date': 1,
                                    'chat': {'id': 1, 'type': 'private'},
                                    'text': 'fresh',
                                },
                            }
                        ]
                    await asyncio.Event().wait()
                    return []

            bot.client = FakeClient()

            task = asyncio.create_task(
                bot.run(timeout=0, drop_pending_updates=True)
            )
            while len(bot.client.calls) < 3:
                await asyncio.sleep(0)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task

            assert received == ['fresh']
            assert bot.client.calls[0] == {
                'offset': -1,
                'limit': 1,
                'timeout': 0,
            }
            assert bot.client.calls[1]['offset'] == 8
            assert bot.client.calls[2]['offset'] == 9

        asyncio.run(main())


class TestChatMemberHelpers:
    def _bot(self):
        return VarnaBot(token='TOKEN')

    def test_get_chat_delegates_and_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.get_chat = AsyncMock(
                return_value={
                    'id': -100,
                    'type': 'supergroup',
                    'title': 'Devs',
                    'accent_color_id': 5,
                    'max_reaction_count': 11,
                    'photo': {
                        'small_file_id': 'small',
                        'small_file_unique_id': 'small-u',
                        'big_file_id': 'big',
                        'big_file_unique_id': 'big-u',
                    },
                }
            )

            result = await bot.get_chat(-100)

            assert isinstance(result, VarnaChatFullInfo)
            assert isinstance(result, VarnaChat)
            assert result.title == 'Devs'
            assert result.accent_color_id == 5
            assert result.max_reaction_count == 11
            assert isinstance(result.photo, VarnaChatPhoto)
            assert result.photo.small_file_id == 'small'
            assert result.photo.bot is bot
            bot.client.get_chat.assert_awaited_once_with(-100)

        asyncio.run(run())

    def test_create_chat_invite_link_delegates_and_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.create_chat_invite_link = AsyncMock(
                return_value={
                    'invite_link': 'https://t.me/+abc',
                    'creator': {'id': 1, 'first_name': 'A'},
                    'creates_join_request': True,
                    'is_primary': False,
                    'is_revoked': False,
                    'name': 'Temporary',
                }
            )

            result = await bot.create_chat_invite_link(
                -100,
                name='Temporary',
                member_limit=100,
            )

            assert isinstance(result, VarnaChatInviteLink)
            assert result.invite_link == 'https://t.me/+abc'
            assert result.name == 'Temporary'
            bot.client.create_chat_invite_link.assert_awaited_once_with(
                -100,
                name='Temporary',
                expire_date=None,
                member_limit=100,
                creates_join_request=None,
            )

        asyncio.run(run())

    def test_edit_chat_invite_link_delegates_and_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.edit_chat_invite_link = AsyncMock(
                return_value={
                    'invite_link': 'https://t.me/+abc',
                    'creator': {'id': 1, 'first_name': 'A'},
                    'creates_join_request': False,
                    'is_primary': False,
                    'is_revoked': False,
                    'name': 'VIP',
                }
            )

            result = await bot.edit_chat_invite_link(
                -100,
                'https://t.me/+abc',
                name='VIP',
                member_limit=50,
            )

            assert isinstance(result, VarnaChatInviteLink)
            assert result.name == 'VIP'
            bot.client.edit_chat_invite_link.assert_awaited_once_with(
                -100,
                'https://t.me/+abc',
                name='VIP',
                expire_date=None,
                member_limit=50,
                creates_join_request=None,
            )

        asyncio.run(run())

    def test_revoke_chat_invite_link_delegates_and_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.revoke_chat_invite_link = AsyncMock(
                return_value={
                    'invite_link': 'https://t.me/+abc',
                    'creator': {'id': 1, 'first_name': 'A'},
                    'creates_join_request': False,
                    'is_primary': False,
                    'is_revoked': True,
                }
            )

            result = await bot.revoke_chat_invite_link(
                -100,
                'https://t.me/+abc',
            )

            assert isinstance(result, VarnaChatInviteLink)
            assert result.is_revoked is True
            bot.client.revoke_chat_invite_link.assert_awaited_once_with(
                -100,
                'https://t.me/+abc',
            )

        asyncio.run(run())

    def test_get_chat_administrators_delegates_and_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.get_chat_administrators = AsyncMock(
                return_value=[
                    {
                        'status': 'creator',
                        'user': {'id': 1, 'first_name': 'A'},
                    }
                ]
            )

            result = await bot.get_chat_administrators(
                -100,
                return_bots=True,
            )

            assert len(result) == 1
            assert isinstance(result[0], VarnaChatMember)
            assert result[0].is_creator is True
            bot.client.get_chat_administrators.assert_awaited_once_with(
                -100,
                return_bots=True,
            )

        asyncio.run(run())

    def test_get_chat_member_count_delegates(self):
        async def run():
            bot = self._bot()
            bot.client.get_chat_member_count = AsyncMock(return_value=42)

            result = await bot.get_chat_member_count(-100)

            assert result == 42
            bot.client.get_chat_member_count.assert_awaited_once_with(-100)

        asyncio.run(run())

    def test_get_chat_member_delegates_and_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.get_chat_member = AsyncMock(
                return_value={
                    'status': 'member',
                    'user': {'id': 42, 'first_name': 'Ada'},
                }
            )

            result = await bot.get_chat_member(-100, 42)

            assert isinstance(result, VarnaChatMember)
            assert result.is_regular_member is True
            bot.client.get_chat_member.assert_awaited_once_with(-100, 42)

        asyncio.run(run())

    def test_get_user_personal_chat_messages_delegates_and_wraps(self):
        async def run():
            bot = self._bot()
            bot.client.get_user_personal_chat_messages = AsyncMock(
                return_value=[
                    {
                        'message_id': 1,
                        'date': 1,
                        'chat': {'id': 1, 'type': 'private'},
                        'text': 'hi',
                    }
                ]
            )

            result = await bot.get_user_personal_chat_messages(42, 20)

            assert len(result) == 1
            assert isinstance(result[0], VarnaMessage)
            assert result[0].text == 'hi'
            assert result[0].bot is bot
            bot.client.get_user_personal_chat_messages.assert_awaited_once_with(
                42,
                20,
            )

        asyncio.run(run())


class TestSendMediaGroup:
    def test_send_media_group_delegates_and_wraps(self):
        async def run():
            bot = VarnaBot(token='TOKEN')
            bot.client.send_media_group = AsyncMock(
                return_value=[
                    {
                        'message_id': 1,
                        'date': 1,
                        'chat': {'id': 5, 'type': 'private'},
                    },
                    {
                        'message_id': 2,
                        'date': 1,
                        'chat': {'id': 5, 'type': 'private'},
                    },
                ]
            )

            media = [InputMediaPhoto('p1')]
            result = await bot.send_media_group(5, media)

            assert len(result) == 2
            assert all(isinstance(item, VarnaMessage) for item in result)
            assert [item.message_id for item in result] == [1, 2]
            assert result[0].bot is bot
            bot.client.send_media_group.assert_awaited_once_with(5, media)

        asyncio.run(run())


class TestSetMessageReaction:
    def test_set_message_reaction_delegates(self):
        async def run():
            bot = VarnaBot(token='TOKEN')
            bot.client.set_message_reaction = AsyncMock(return_value=True)

            result = await bot.set_message_reaction(
                VarnaChat({'id': 5, 'type': 'private'}),
                8,
                [{'type': 'emoji', 'emoji': '❤'}],
                is_big=True,
            )

            assert result is True
            bot.client.set_message_reaction.assert_awaited_once_with(
                5,
                8,
                [{'type': 'emoji', 'emoji': '❤'}],
                is_big=True,
            )

        asyncio.run(run())

    def test_set_message_reaction_accepts_reaction_objects(self):
        async def run():
            bot = VarnaBot(token='TOKEN')
            bot.client.set_message_reaction = AsyncMock(return_value=True)

            reaction = emoji_reaction('❤')
            result = await bot.set_message_reaction(5, 8, [reaction])

            assert result is True
            bot.client.set_message_reaction.assert_awaited_once_with(
                5,
                8,
                [reaction],
                is_big=None,
            )

        asyncio.run(run())
