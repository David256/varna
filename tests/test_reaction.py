"""Tests for the ReactionType model helpers."""

import pytest

from varna.client import _to_jsonable
from varna.models import (
    VarnaReactionType,
    VarnaReactionTypeCustomEmoji,
    VarnaReactionTypeEmoji,
    VarnaReactionTypePaid,
    custom_emoji_reaction,
    emoji_reaction,
    paid_reaction,
)


class TestVarnaReactionTypeEmoji:
    def test_to_dict(self):
        reaction = VarnaReactionTypeEmoji('❤')

        assert reaction.emoji == '❤'
        assert reaction.to_dict() == {'type': 'emoji', 'emoji': '❤'}

    def test_empty_emoji_raises(self):
        with pytest.raises(ValueError, match='emoji must not be empty'):
            VarnaReactionTypeEmoji('')


class TestVarnaReactionTypeCustomEmoji:
    def test_to_dict(self):
        reaction = VarnaReactionTypeCustomEmoji('custom-id')

        assert reaction.custom_emoji_id == 'custom-id'
        assert reaction.to_dict() == {
            'type': 'custom_emoji',
            'custom_emoji_id': 'custom-id',
        }

    def test_empty_id_raises(self):
        with pytest.raises(ValueError, match='must not be empty'):
            VarnaReactionTypeCustomEmoji('')


class TestVarnaReactionTypePaid:
    def test_to_dict(self):
        assert VarnaReactionTypePaid().to_dict() == {'type': 'paid'}


class TestVarnaReactionTypeFromDict:
    def test_emoji(self):
        reaction = VarnaReactionType.from_dict(
            {'type': 'emoji', 'emoji': '👍'}
        )

        assert isinstance(reaction, VarnaReactionTypeEmoji)
        assert reaction.emoji == '👍'

    def test_custom_emoji(self):
        reaction = VarnaReactionType.from_dict(
            {'type': 'custom_emoji', 'custom_emoji_id': 'abc'}
        )

        assert isinstance(reaction, VarnaReactionTypeCustomEmoji)
        assert reaction.custom_emoji_id == 'abc'

    def test_paid(self):
        reaction = VarnaReactionType.from_dict({'type': 'paid'})

        assert isinstance(reaction, VarnaReactionTypePaid)

    def test_unknown_type_raises(self):
        with pytest.raises(ValueError, match='unknown reaction type'):
            VarnaReactionType.from_dict({'type': 'unknown'})


class TestReactionHelpers:
    def test_emoji_reaction(self):
        assert emoji_reaction('🔥').to_dict() == {
            'type': 'emoji',
            'emoji': '🔥',
        }

    def test_custom_emoji_reaction(self):
        assert custom_emoji_reaction('id').to_dict() == {
            'type': 'custom_emoji',
            'custom_emoji_id': 'id',
        }

    def test_paid_reaction(self):
        assert paid_reaction().to_dict() == {'type': 'paid'}


class TestReactionSerialization:
    def test_mixed_reactions_serialize(self):
        payload = _to_jsonable(
            [
                VarnaReactionTypeEmoji('❤'),
                VarnaReactionTypeCustomEmoji('abc'),
                VarnaReactionTypePaid(),
            ]
        )

        assert payload == [
            {'type': 'emoji', 'emoji': '❤'},
            {'type': 'custom_emoji', 'custom_emoji_id': 'abc'},
            {'type': 'paid'},
        ]
