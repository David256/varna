"""Tests for message entity processing (offline parsing)."""

import pytest

from varna.command import VarnaCommand
from varna.models import (
    VarnaMessage,
    VarnaMessageEntities,
    VarnaMessageEntity,
)


class TestVarnaMessageEntity:
    def test_parses_full_text_link_entity(self):
        entity = VarnaMessageEntity(
            {
                'type': 'text_link',
                'offset': 0,
                'length': 10,
                'url': 'https://example.com',
            }
        )

        assert entity.type == 'text_link'
        assert entity.offset == 0
        assert entity.length == 10
        assert entity.url == 'https://example.com'
        assert entity.language is None
        assert entity.custom_emoji_id is None
        assert entity.user is None

    def test_parses_text_mention_entity(self):
        entity = VarnaMessageEntity(
            {
                'type': 'text_mention',
                'offset': 0,
                'length': 3,
                'user': {'id': 42, 'first_name': 'Ada'},
            }
        )

        assert entity.type == 'text_mention'
        assert entity.user is not None
        assert entity.user.id == 42
        assert entity.user.first_name == 'Ada'

    def test_parses_pre_and_custom_emoji_entities(self):
        pre = VarnaMessageEntity(
            {'type': 'pre', 'offset': 0, 'length': 5, 'language': 'python'}
        )
        emoji = VarnaMessageEntity(
            {
                'type': 'custom_emoji',
                'offset': 0,
                'length': 2,
                'custom_emoji_id': 'e1',
            }
        )

        assert pre.language == 'python'
        assert emoji.custom_emoji_id == 'e1'

    def test_required_fields(self):
        with pytest.raises(KeyError):
            VarnaMessageEntity({'offset': 0, 'length': 1})
        with pytest.raises(KeyError):
            VarnaMessageEntity({'type': 'bold', 'length': 1})
        with pytest.raises(KeyError):
            VarnaMessageEntity({'type': 'bold', 'offset': 0})

    def test_text_extraction(self):
        entity = VarnaMessageEntity(
            {'type': 'url', 'offset': 6, 'length': 19},
            text='visit https://example.com now',
        )

        assert entity.text == 'https://example.com'

    def test_text_extraction_handles_utf16_offsets(self):
        # '😀' is two UTF-16 code units but one Python code point.
        entity = VarnaMessageEntity(
            {'type': 'custom_emoji', 'offset': 1, 'length': 2},
            text='a😀b',
        )

        assert entity.text == '😀'

    def test_text_is_none_without_message_text(self):
        entity = VarnaMessageEntity({'type': 'url', 'offset': 0, 'length': 10})

        assert entity.text is None

    @pytest.mark.parametrize(
        'entity_type,attribute',
        [
            ('url', 'is_url'),
            ('text_link', 'is_text_link'),
            ('mention', 'is_mention'),
            ('text_mention', 'is_text_mention'),
            ('hashtag', 'is_hashtag'),
            ('bot_command', 'is_bot_command'),
        ],
    )
    def test_type_helpers(self, entity_type, attribute):
        entity = VarnaMessageEntity(
            {'type': entity_type, 'offset': 0, 'length': 1}
        )

        assert getattr(entity, attribute) is True

    def test_type_helpers_false_for_other_types(self):
        entity = VarnaMessageEntity({'type': 'bold', 'offset': 0, 'length': 1})

        assert entity.is_url is False
        assert entity.is_bot_command is False


class TestVarnaMessageEntities:
    def test_iter_len_getitem_bool(self):
        collection = VarnaMessageEntities(
            [
                {'type': 'bold', 'offset': 0, 'length': 1},
                {'type': 'italic', 'offset': 1, 'length': 1},
            ],
            text='ab',
        )

        assert len(collection) == 2
        assert list(collection) == collection._entities
        assert collection[0].type == 'bold'
        assert collection[1].type == 'italic'
        assert bool(collection) is True
        assert not VarnaMessageEntities([])

    def test_of_type(self):
        collection = VarnaMessageEntities(
            [
                {'type': 'bold', 'offset': 0, 'length': 1},
                {'type': 'italic', 'offset': 1, 'length': 1},
                {'type': 'bold', 'offset': 2, 'length': 1},
            ]
        )

        bold = collection.of_type('bold')
        assert len(bold) == 2
        assert all(entity.type == 'bold' for entity in bold)

    def test_urls_combines_url_and_text_link(self):
        collection = VarnaMessageEntities(
            [
                {'type': 'url', 'offset': 0, 'length': 13},
                {
                    'type': 'text_link',
                    'offset': 14,
                    'length': 5,
                    'url': 'https://b.com',
                },
            ],
            text='https://a.com click',
        )

        assert collection.urls == ['https://a.com', 'https://b.com']

    def test_text_links(self):
        collection = VarnaMessageEntities(
            [
                {
                    'type': 'text_link',
                    'offset': 0,
                    'length': 4,
                    'url': 'https://example.com',
                },
            ],
            text='here',
        )

        assert collection.text_links == [('here', 'https://example.com')]

    def test_mentions(self):
        collection = VarnaMessageEntities(
            [
                {'type': 'mention', 'offset': 0, 'length': 4},
                {'type': 'text_mention', 'offset': 5, 'length': 3},
            ],
            text='@ada Ada',
        )

        assert collection.mentions == ['ada', 'Ada']

    def test_hashtags_strip_prefix(self):
        collection = VarnaMessageEntities(
            [
                {'type': 'hashtag', 'offset': 0, 'length': 5},
            ],
            text='#hola',
        )

        assert collection.hashtags == ['hola']

    def test_commands_parse_bot_command(self):
        collection = VarnaMessageEntities(
            [
                {'type': 'bot_command', 'offset': 0, 'length': 12},
            ],
            text='/start@MyBot',
        )

        commands = collection.commands
        assert len(commands) == 1
        assert isinstance(commands[0], VarnaCommand)
        assert commands[0].command == 'start'
        assert commands[0].bot_username == 'MyBot'

    def test_emails_and_phone_numbers(self):
        collection = VarnaMessageEntities(
            [
                {'type': 'email', 'offset': 0, 'length': 13},
                {'type': 'phone_number', 'offset': 14, 'length': 15},
            ],
            text='a@example.com +1-212-555-0123',
        )

        assert collection.emails == ['a@example.com']
        assert collection.phone_numbers == ['+1-212-555-0123']

    def test_empty_collection_returns_empty_results(self):
        collection = VarnaMessageEntities([])

        assert collection.urls == []
        assert collection.mentions == []
        assert collection.hashtags == []
        assert collection.commands == []


class TestVarnaMessageIntegration:
    def test_message_exposes_processed_entities(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'hola @ada',
                'entities': [
                    {'type': 'mention', 'offset': 5, 'length': 4},
                ],
            }
        )

        assert message.entities == [
            {'type': 'mention', 'offset': 5, 'length': 4}
        ]
        assert isinstance(message.message_entities, VarnaMessageEntities)
        assert len(message.message_entities) == 1
        assert message.message_entities[0].text == '@ada'
        assert message.message_entities.mentions == ['ada']

    def test_message_urls_uses_entity_collection(self):
        message = VarnaMessage(
            {
                'message_id': 1,
                'date': 1600000000,
                'chat': {'id': 1, 'type': 'private'},
                'text': 'visit https://example.com now',
                'entities': [
                    {'type': 'url', 'offset': 6, 'length': 19},
                ],
            }
        )

        assert message.urls == ['https://example.com']
