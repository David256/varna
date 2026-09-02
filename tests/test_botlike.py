"""Tests for the BotLike structural protocol."""

from varna import BotLike, VarnaBot


class TestBotLike:
    def test_varna_bot_is_botlike(self):
        bot = VarnaBot(token='TOKEN')

        assert isinstance(bot, BotLike)

    def test_non_bot_is_not_botlike(self):
        class NotABot:
            pass

        assert not isinstance(NotABot(), BotLike)
