"""Tests for chosen inline result parsing and dispatch (offline)."""

import asyncio

import pytest

from varna.bot import VarnaBot
from varna.event import EventHandler, EventType
from varna.models import VarnaChosenInlineResult, VarnaUpdate


CHOSEN_INLINE_RESULT_JSON = {
    'result_id': 'r1',
    'from': {
        'id': 42,
        'is_bot': False,
        'first_name': 'Ada',
        'username': 'ada',
    },
    'query': 'varna',
    'location': {'latitude': 1.0, 'longitude': 2.0},
    'inline_message_id': 'im1',
}


class TestVarnaChosenInlineResult:
    def test_parses_full_chosen_inline_result(self):
        result = VarnaChosenInlineResult(CHOSEN_INLINE_RESULT_JSON)

        assert result.result_id == 'r1'
        assert result.from_user.id == 42
        assert result.from_user.username == 'ada'
        assert result.query == 'varna'
        assert result.location == {'latitude': 1.0, 'longitude': 2.0}
        assert result.inline_message_id == 'im1'

    def test_parses_minimal_chosen_inline_result(self):
        result = VarnaChosenInlineResult(
            {
                'result_id': 'r2',
                'from': {'id': 1, 'first_name': 'X'},
                'query': '',
            }
        )

        assert result.location is None
        assert result.inline_message_id is None

    def test_result_id_is_required(self):
        with pytest.raises(KeyError):
            VarnaChosenInlineResult(
                {
                    'from': {'id': 1, 'first_name': 'X'},
                    'query': '',
                }
            )

    def test_from_user_is_required(self):
        with pytest.raises(KeyError):
            VarnaChosenInlineResult(
                {
                    'result_id': 'r',
                    'query': '',
                }
            )

    def test_query_is_required(self):
        with pytest.raises(KeyError):
            VarnaChosenInlineResult(
                {
                    'result_id': 'r',
                    'from': {'id': 1, 'first_name': 'X'},
                }
            )


class TestVarnaUpdateChosenInlineResult:
    def test_parses_chosen_inline_result(self):
        update = VarnaUpdate(
            {'update_id': 9, 'chosen_inline_result': CHOSEN_INLINE_RESULT_JSON}
        )

        assert update.chosen_inline_result is not None
        assert update.chosen_inline_result.result_id == 'r1'
        assert update.chosen_inline_result.from_user.id == 42

    def test_no_chosen_inline_result(self):
        update = VarnaUpdate({'update_id': 10})

        assert update.chosen_inline_result is None


class TestBotChosenInlineResultDispatch:
    def test_registers_chosen_inline_result_listener(self):
        class Listener:
            def __init__(self, varna):
                self.varna = varna

            @EventHandler(EventType.CHOSEN_INLINE_RESULT)
            async def on_chosen_inline_result(self, chosen_inline_result):
                pass

        bot = VarnaBot(token='TOKEN')
        bot.add_listener(Listener)

        assert any(
            'on_chosen_inline_result' in key
            for key in bot.event_listener.listeners[
                EventType.CHOSEN_INLINE_RESULT
            ]
        )

    def test_dispatches_chosen_inline_result(self):
        async def run():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.CHOSEN_INLINE_RESULT)
                async def on_chosen_inline_result(self, chosen_inline_result):
                    received.append(chosen_inline_result.result_id)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_update(
                {
                    'update_id': 4,
                    'chosen_inline_result': CHOSEN_INLINE_RESULT_JSON,
                }
            )

            assert received == ['r1']

        asyncio.run(run())

    def test_chosen_inline_result_not_dispatched_to_inline_query(self):
        async def run():
            received = []

            class Listener:
                def __init__(self, varna):
                    self.varna = varna

                @EventHandler(EventType.INLINE_QUERY)
                async def on_inline_query(self, inline_query):
                    received.append(inline_query.query)

            bot = VarnaBot(token='TOKEN')
            bot.add_listener(Listener)

            await bot.process_update(
                {
                    'update_id': 5,
                    'chosen_inline_result': CHOSEN_INLINE_RESULT_JSON,
                }
            )

            assert received == []

        asyncio.run(run())
