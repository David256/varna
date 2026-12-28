"""Tests for VarnaClient (offline, with mocked HTTP)."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from varna.client import DEFAULT_REQUEST_TIMEOUT, TelegramError, VarnaClient
from varna.input_file import InputFile
from varna.models import InputMediaPhoto, InputMediaVideo, emoji_reaction


class TestVarnaClientInit:
    def test_requires_token(self):
        with pytest.raises(ValueError, match='token must not be empty'):
            VarnaClient('')

    def test_method_url(self):
        client = VarnaClient('TOKEN')
        assert (
            client._method_url('getMe')
            == 'https://api.telegram.org/botTOKEN/getMe'
        )

    def test_base_url_trailing_slash_is_stripped(self):
        client = VarnaClient('TOKEN', base_url='https://example.com/')
        assert (
            client._method_url('getMe') == 'https://example.com/botTOKEN/getMe'
        )


class TestApiRequest:
    def _client(self):
        return VarnaClient('TOKEN')

    def test_success_returns_full_response(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {"id": 1}}')
            )

            response = await client.api_request('getMe')

            assert response == {'ok': True, 'result': {'id': 1}}

            url, body, timeout = client._post.call_args[0]
            assert url == 'https://api.telegram.org/botTOKEN/getMe'
            assert json.loads(body.decode('utf-8')) == {}
            assert timeout == DEFAULT_REQUEST_TIMEOUT

        asyncio.run(run())

    def test_filters_none_params(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": []}')
            )

            await client.api_request(
                'getUpdates',
                offset=None,
                limit=10,
                timeout=5,
            )

            body = json.loads(client._post.call_args[0][1].decode('utf-8'))
            assert body == {'limit': 10, 'timeout': 5}

        asyncio.run(run())

    def test_serializes_to_dict_objects(self):
        async def run():
            class Markup:
                def to_dict(self):
                    return {
                        'inline_keyboard': [
                            [{'text': 'A', 'callback_data': 'a'}]
                        ]
                    }

            client = self._client()
            client._post = MagicMock(
                return_value=(200, '{"ok": true, "result": {}}')
            )

            await client.api_request(
                'sendMessage',
                chat_id=1,
                text='x',
                reply_markup=Markup(),
            )

            body = json.loads(client._post.call_args[0][1].decode('utf-8'))
            assert body['reply_markup'] == {
                'inline_keyboard': [[{'text': 'A', 'callback_data': 'a'}]]
            }

        asyncio.run(run())

    def test_raises_on_telegram_error_response(self):
        async def run():
            client = self._client()
            client._post = MagicMock(
                return_value=(
                    200,
                    (
                        '{"ok": false, "error_code": 400, "description": "Bad Request"}'
                    ),
                )
            )

            with pytest.raises(TelegramError) as exc_info:
                await client.api_request('sendMessage', chat_id=1, text='x')

            assert exc_info.value.error_code == 400
            assert exc_info.value.description == 'Bad Request'

        asyncio.run(run())

    def test_raises_on_http_error_status(self):
        async def run():
            client = self._client()
            client._post = MagicMock(return_value=(500, 'oops'))

            with pytest.raises(TelegramError) as exc_info:
                await client.api_request('getMe')

            assert exc_info.value.error_code == 500

        asyncio.run(run())

    def test_raises_on_invalid_json_with_200(self):
        async def run():
            client = self._client()
            client._post = MagicMock(return_value=(200, 'not json'))

            with pytest.raises(TelegramError, match='invalid JSON'):
                await client.api_request('getMe')

        asyncio.run(run())


class TestSendMessage:
    def test_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 7}}
            )

            result = await client.send_message(
                123,
                'hello',
                reply_to_message_id=5,
            )

            assert result == {'message_id': 7}
            assert client.api_request.call_args.kwargs == {
                'chat_id': 123,
                'text': 'hello',
                'reply_to_message_id': 5,
                'receiver_user_id': None,
                'callback_query_id': None,
            }

        asyncio.run(run())

    def test_omits_reply_to_message_id_when_none(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 7}}
            )

            await client.send_message(123, 'hello')

            kwargs = client.api_request.call_args.kwargs
            assert kwargs['chat_id'] == 123
            assert kwargs['text'] == 'hello'
            assert (
                'reply_to_message_id' not in kwargs
                or kwargs['reply_to_message_id'] is None
            )

        asyncio.run(run())


class TestSendChatAction:
    def test_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.send_chat_action(123, 'typing')

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': 123,
                'action': 'typing',
            }

        asyncio.run(run())


class TestGetMe:
    def test_returns_result(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': {'id': 1, 'username': 'bot'},
                }
            )

            result = await client.get_me()

            assert result == {'id': 1, 'username': 'bot'}
            client.api_request.assert_awaited_once_with('getMe')

        asyncio.run(run())


class TestGetUpdates:
    def test_returns_result(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': [{'update_id': 1}]}
            )

            result = await client.get_updates()

            assert result == [{'update_id': 1}]
            kwargs = client.api_request.call_args.kwargs
            assert kwargs['request_timeout'] == DEFAULT_REQUEST_TIMEOUT

        asyncio.run(run())

    def test_extends_http_timeout_for_long_polling(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': []}
            )

            await client.get_updates(timeout=50)

            kwargs = client.api_request.call_args.kwargs
            assert kwargs['request_timeout'] == 80.0  # 50 + 30
            assert kwargs['timeout'] == 50

        asyncio.run(run())


class TestAnswerCallbackQuery:
    def test_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.answer_callback_query(
                'cb1',
                text='ok',
                show_alert=True,
            )

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'callback_query_id': 'cb1',
                'text': 'ok',
                'show_alert': True,
                'url': None,
                'cache_time': None,
            }

        asyncio.run(run())


class TestChatJoinRequest:
    def test_approve_chat_join_request_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.approve_chat_join_request(-100, 42)

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100,
                'user_id': 42,
            }

        asyncio.run(run())

    def test_decline_chat_join_request_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.decline_chat_join_request(-100, 42)

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100,
                'user_id': 42,
            }

        asyncio.run(run())


class TestEditMessage:
    def test_edit_message_text_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 9}}
            )

            result = await client.edit_message_text(
                5,
                8,
                'nuevo',
                parse_mode='HTML',
            )

            assert result == {'message_id': 9}
            assert client.api_request.call_args.kwargs == {
                'chat_id': 5,
                'message_id': 8,
                'text': 'nuevo',
                'parse_mode': 'HTML',
            }

        asyncio.run(run())

    def test_edit_message_caption_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': {'message_id': 9}}
            )

            result = await client.edit_message_caption(5, 8, 'caption')

            assert result == {'message_id': 9}
            assert client.api_request.call_args.kwargs == {
                'chat_id': 5,
                'message_id': 8,
                'caption': 'caption',
            }

        asyncio.run(run())


class TestDeleteMessage:
    def test_delete_message_returns_result(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.delete_message(5, 8)

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': 5,
                'message_id': 8,
            }

        asyncio.run(run())


class TestSetMessageReaction:
    def test_set_message_reaction_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            result = await client.set_message_reaction(
                5,
                8,
                [{'type': 'emoji', 'emoji': '❤'}],
                is_big=True,
            )

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': 5,
                'message_id': 8,
                'reaction': [{'type': 'emoji', 'emoji': '❤'}],
                'is_big': True,
            }

        asyncio.run(run())

    def test_set_message_reaction_accepts_reaction_objects(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': True}
            )

            reaction = emoji_reaction('❤')
            result = await client.set_message_reaction(5, 8, [reaction])

            assert result is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': 5,
                'message_id': 8,
                'reaction': [reaction],
                'is_big': None,
            }

        asyncio.run(run())


class TestSendMediaGroup:
    def test_send_media_group_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': [
                        {'message_id': 1},
                        {'message_id': 2},
                    ],
                }
            )

            media = [InputMediaPhoto('p1'), InputMediaVideo('v1')]
            result = await client.send_media_group(
                5,
                media,
                disable_notification=True,
            )

            assert result == [{'message_id': 1}, {'message_id': 2}]
            assert client.api_request.call_args.kwargs == {
                'chat_id': 5,
                'media': media,
                'business_connection_id': None,
                'message_thread_id': None,
                'direct_messages_topic_id': None,
                'disable_notification': True,
                'protect_content': None,
                'allow_paid_broadcast': None,
                'message_effect_id': None,
                'reply_parameters': None,
            }

        asyncio.run(run())

    def test_send_media_group_uploads_input_files(self):
        async def run():
            client = VarnaClient('TOKEN')
            client._post = MagicMock(
                return_value=(
                    200,
                    '{"ok": true, "result": [{"message_id": 1}]}',
                )
            )

            media = [
                InputMediaPhoto(InputFile(b'PHOTO', filename='a.jpg')),
                InputMediaVideo('video-file-id'),
            ]
            await client.send_media_group(5, media)

            url, body, _timeout = client._post.call_args[0]
            kwargs = client._post.call_args.kwargs

            assert url == 'https://api.telegram.org/botTOKEN/sendMediaGroup'
            assert 'multipart/form-data; boundary=' in kwargs['content_type']
            assert b'PHOTO' in body
            assert b'name="media0"; filename="a.jpg"' in body
            assert b'attach://media0' in body

        asyncio.run(run())


class TestGetChat:
    def test_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': {
                        'id': -100,
                        'type': 'supergroup',
                        'title': 'Devs',
                    },
                }
            )

            result = await client.get_chat(-100)

            assert result == {
                'id': -100,
                'type': 'supergroup',
                'title': 'Devs',
            }
            assert client.api_request.call_args.kwargs == {'chat_id': -100}

        asyncio.run(run())


class TestCreateChatInviteLink:
    def test_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': {
                        'invite_link': 'https://t.me/+abc',
                        'creator': {'id': 1, 'first_name': 'A'},
                        'creates_join_request': True,
                        'is_primary': False,
                        'is_revoked': False,
                    },
                }
            )

            result = await client.create_chat_invite_link(
                -100,
                name='Temporary',
                expire_date=1_700_000_000,
                member_limit=100,
                creates_join_request=True,
            )

            assert result['invite_link'] == 'https://t.me/+abc'
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100,
                'name': 'Temporary',
                'expire_date': 1_700_000_000,
                'member_limit': 100,
                'creates_join_request': True,
            }

        asyncio.run(run())


class TestEditChatInviteLink:
    def test_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': {
                        'invite_link': 'https://t.me/+abc',
                        'creator': {'id': 1, 'first_name': 'A'},
                        'creates_join_request': False,
                        'is_primary': False,
                        'is_revoked': False,
                    },
                }
            )

            result = await client.edit_chat_invite_link(
                -100,
                'https://t.me/+abc',
                name='VIP',
                member_limit=50,
            )

            assert result['invite_link'] == 'https://t.me/+abc'
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100,
                'invite_link': 'https://t.me/+abc',
                'name': 'VIP',
                'expire_date': None,
                'member_limit': 50,
                'creates_join_request': None,
            }

        asyncio.run(run())


class TestRevokeChatInviteLink:
    def test_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': {
                        'invite_link': 'https://t.me/+abc',
                        'creator': {'id': 1, 'first_name': 'A'},
                        'creates_join_request': False,
                        'is_primary': False,
                        'is_revoked': True,
                    },
                }
            )

            result = await client.revoke_chat_invite_link(
                -100,
                'https://t.me/+abc',
            )

            assert result['is_revoked'] is True
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100,
                'invite_link': 'https://t.me/+abc',
            }

        asyncio.run(run())


class TestGetChatAdministrators:
    def test_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': [
                        {
                            'status': 'creator',
                            'user': {'id': 1, 'first_name': 'A'},
                        }
                    ],
                }
            )

            result = await client.get_chat_administrators(
                -100,
                return_bots=True,
            )

            assert result == [
                {'status': 'creator', 'user': {'id': 1, 'first_name': 'A'}}
            ]
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100,
                'return_bots': True,
            }

        asyncio.run(run())

    def test_omits_return_bots_when_none(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': []}
            )

            await client.get_chat_administrators(-100)

            kwargs = client.api_request.call_args.kwargs
            assert kwargs['chat_id'] == -100
            assert kwargs['return_bots'] is None

        asyncio.run(run())


class TestGetChatMemberCount:
    def test_returns_result(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={'ok': True, 'result': 42}
            )

            result = await client.get_chat_member_count(-100)

            assert result == 42
            assert client.api_request.call_args.kwargs == {'chat_id': -100}

        asyncio.run(run())


class TestGetChatMember:
    def test_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': {
                        'status': 'member',
                        'user': {'id': 42, 'first_name': 'Ada'},
                    },
                }
            )

            result = await client.get_chat_member(-100, 42)

            assert result == {
                'status': 'member',
                'user': {'id': 42, 'first_name': 'Ada'},
            }
            assert client.api_request.call_args.kwargs == {
                'chat_id': -100,
                'user_id': 42,
            }

        asyncio.run(run())


class TestGetUserPersonalChatMessages:
    def test_returns_result_and_forwards_params(self):
        async def run():
            client = VarnaClient('TOKEN')
            client.api_request = AsyncMock(
                return_value={
                    'ok': True,
                    'result': [
                        {
                            'message_id': 1,
                            'date': 1,
                            'chat': {'id': 1, 'type': 'private'},
                            'text': 'hi',
                        }
                    ],
                }
            )

            result = await client.get_user_personal_chat_messages(42, 20)

            assert result == [
                {
                    'message_id': 1,
                    'date': 1,
                    'chat': {'id': 1, 'type': 'private'},
                    'text': 'hi',
                }
            ]
            assert client.api_request.call_args.kwargs == {
                'user_id': 42,
                'limit': 20,
            }

        asyncio.run(run())


class TestTelegramError:
    def test_from_response_with_code(self):
        error = TelegramError.from_response(
            {'error_code': 403, 'description': 'Forbidden'}
        )

        assert error.error_code == 403
        assert error.description == 'Forbidden'
        assert str(error) == '[403] Forbidden'

    def test_from_response_without_code(self):
        error = TelegramError.from_response({'description': 'unknown'})

        assert error.error_code is None
        assert str(error) == 'unknown'
