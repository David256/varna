"""Tests for VarnaChatAction and VarnaMessage.action."""

import asyncio

import pytest

from varna.models import VarnaChatAction, VarnaMessage


class TestVarnaChatAction:
    def test_all_contains_every_telegram_chat_action(self):
        assert VarnaChatAction.ALL == (
            'typing',
            'upload_photo',
            'record_video',
            'upload_video',
            'record_voice',
            'upload_voice',
            'upload_document',
            'choose_sticker',
            'find_location',
            'record_video_note',
            'upload_video_note',
        )

    def test_typing_sends_action(self):
        async def run():
            calls = []

            class FakeClient:
                async def send_chat_action(self, chat_id, action):
                    calls.append((chat_id, action))
                    return True

            action = VarnaChatAction(10, FakeClient())

            result = await action.typing()

            assert result is True
            assert calls == [(10, 'typing')]

        asyncio.run(run())

    def test_uploading_photo_is_alias_of_upload_photo(self):
        async def run():
            calls = []

            class FakeClient:
                async def send_chat_action(self, chat_id, action):
                    calls.append((chat_id, action))
                    return True

            action = VarnaChatAction(10, FakeClient())

            await action.uploading_photo()

            assert calls == [(10, 'upload_photo')]

        asyncio.run(run())

    def test_send_without_client_raises(self):
        async def run():
            action = VarnaChatAction(10)

            with pytest.raises(RuntimeError, match='no client attached'):
                await action.typing()

        asyncio.run(run())


class TestMessageAction:
    def test_action_is_bound_to_chat_and_client(self):
        client = object()

        message = VarnaMessage(
            {
                'message_id': 55,
                'date': 1600000000,
                'chat': {'id': 10, 'type': 'private'},
                'text': 'hi',
            },
            client=client,
        )

        assert isinstance(message.action, VarnaChatAction)
        assert message.action.chat_id == 10
        assert message.action.client is client
