"""Tests for the inline keyboard helpers (offline serialization)."""

import pytest

from varna.models import (
    ForceReply,
    InlineKeyboardBuilder,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    button,
    keyboard,
)


class TestInlineKeyboardButton:
    def test_callback_button(self):
        btn = InlineKeyboardButton('Yes', callback_data='yes')

        assert btn.to_dict() == {'text': 'Yes', 'callback_data': 'yes'}

    def test_url_button(self):
        btn = InlineKeyboardButton('Open', url='https://example.com')

        assert btn.to_dict() == {'text': 'Open', 'url': 'https://example.com'}

    def test_omits_none_fields(self):
        btn = InlineKeyboardButton('X', callback_data='x')

        assert btn.to_dict() == {'text': 'X', 'callback_data': 'x'}
        assert 'url' not in btn.to_dict()

    def test_empty_text_raises(self):
        with pytest.raises(ValueError, match='must not be empty'):
            InlineKeyboardButton('')

    def test_all_fields_serialized(self):
        btn = InlineKeyboardButton(
            'All',
            callback_data='cb',
            url='https://example.com',
            web_app={'url': 'https://app.example.com'},
            login_url={'url': 'https://login.example.com'},
            switch_inline_query='query',
            switch_inline_query_current_chat='chat-query',
            switch_inline_query_chosen_chat={
                'query': 'q',
                'allow_user_chats': True,
            },
            copy_text={'text': 'copy me'},
            callback_game={},
            pay=True,
        )

        assert btn.to_dict() == {
            'text': 'All',
            'callback_data': 'cb',
            'url': 'https://example.com',
            'web_app': {'url': 'https://app.example.com'},
            'login_url': {'url': 'https://login.example.com'},
            'switch_inline_query': 'query',
            'switch_inline_query_current_chat': 'chat-query',
            'switch_inline_query_chosen_chat': {
                'query': 'q',
                'allow_user_chats': True,
            },
            'copy_text': {'text': 'copy me'},
            'callback_game': {},
            'pay': True,
        }

    def test_button_helper(self):
        btn = button('Go', callback_data='go')

        assert isinstance(btn, InlineKeyboardButton)
        assert btn.to_dict() == {'text': 'Go', 'callback_data': 'go'}


class TestInlineKeyboardMarkup:
    def test_empty_keyboard(self):
        assert InlineKeyboardMarkup().to_dict() == {'inline_keyboard': []}

    def test_rows_serialize(self):
        markup = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton('A', callback_data='a'),
                    InlineKeyboardButton('B', callback_data='b'),
                ],
                [InlineKeyboardButton('C', callback_data='c')],
            ]
        )

        assert markup.to_dict() == {
            'inline_keyboard': [
                [
                    {'text': 'A', 'callback_data': 'a'},
                    {'text': 'B', 'callback_data': 'b'},
                ],
                [{'text': 'C', 'callback_data': 'c'}],
            ]
        }

    def test_from_grid(self):
        markup = InlineKeyboardMarkup.from_grid(
            [
                InlineKeyboardButton(str(i), callback_data=str(i))
                for i in range(5)
            ],
            columns=2,
        )

        rows = markup.to_dict()['inline_keyboard']
        assert [len(row) for row in rows] == [2, 2, 1]

    def test_from_grid_single_column(self):
        markup = InlineKeyboardMarkup.from_grid(
            [InlineKeyboardButton('A', callback_data='a')],
        )

        assert markup.to_dict()['inline_keyboard'] == [
            [{'text': 'A', 'callback_data': 'a'}]
        ]

    def test_from_grid_invalid_columns(self):
        with pytest.raises(ValueError, match='at least 1'):
            InlineKeyboardMarkup.from_grid([], columns=0)


class TestInlineKeyboardBuilder:
    def test_row(self):
        builder = InlineKeyboardBuilder().row(
            InlineKeyboardButton('A', callback_data='a'),
            InlineKeyboardButton('B', callback_data='b'),
        )

        assert builder.build().to_dict() == {
            'inline_keyboard': [
                [
                    {'text': 'A', 'callback_data': 'a'},
                    {'text': 'B', 'callback_data': 'b'},
                ]
            ]
        }

    def test_add_appends_to_current_row(self):
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton('A', callback_data='a'))
        builder.add(InlineKeyboardButton('B', callback_data='b'))

        assert builder.build().to_dict()['inline_keyboard'] == [
            [
                {'text': 'A', 'callback_data': 'a'},
                {'text': 'B', 'callback_data': 'b'},
            ]
        ]

    def test_column_places_each_button_on_own_row(self):
        builder = InlineKeyboardBuilder().column(
            InlineKeyboardButton('A', callback_data='a'),
            InlineKeyboardButton('B', callback_data='b'),
        )

        assert builder.build().to_dict()['inline_keyboard'] == [
            [{'text': 'A', 'callback_data': 'a'}],
            [{'text': 'B', 'callback_data': 'b'}],
        ]

    def test_chained_mixed_layout(self):
        markup = (
            InlineKeyboardBuilder()
            .row(
                InlineKeyboardButton('Yes', callback_data='yes'),
                InlineKeyboardButton('No', callback_data='no'),
            )
            .column(InlineKeyboardButton('Cancel', callback_data='cancel'))
            .build()
        )

        assert markup.to_dict() == {
            'inline_keyboard': [
                [
                    {'text': 'Yes', 'callback_data': 'yes'},
                    {'text': 'No', 'callback_data': 'no'},
                ],
                [{'text': 'Cancel', 'callback_data': 'cancel'}],
            ]
        }

    def test_to_dict(self):
        assert InlineKeyboardBuilder().to_dict() == {'inline_keyboard': []}

    def test_keyboard_helper(self):
        builder = keyboard()

        assert isinstance(builder, InlineKeyboardBuilder)
        assert builder.to_dict() == {'inline_keyboard': []}


class TestKeyboardButton:
    def test_text_button(self):
        btn = KeyboardButton('Hello')

        assert btn.to_dict() == {'text': 'Hello'}

    def test_request_contact(self):
        btn = KeyboardButton('Share', request_contact=True)

        assert btn.to_dict() == {'text': 'Share', 'request_contact': True}

    def test_omits_none_fields(self):
        btn = KeyboardButton('X')

        assert btn.to_dict() == {'text': 'X'}
        assert 'request_location' not in btn.to_dict()

    def test_empty_text_raises(self):
        with pytest.raises(ValueError, match='must not be empty'):
            KeyboardButton('')

    def test_all_fields_serialized(self):
        btn = KeyboardButton(
            'All',
            icon_custom_emoji_id='emoji-id',
            style='primary',
            request_users={'request_id': 1},
            request_chat={'request_id': 2, 'chat_is_channel': True},
            request_managed_bot={'request_id': 3},
            request_contact=True,
            request_location=True,
            request_poll={'type': 'quiz'},
            web_app={'url': 'https://app.example.com'},
        )

        assert btn.to_dict() == {
            'text': 'All',
            'icon_custom_emoji_id': 'emoji-id',
            'style': 'primary',
            'request_users': {'request_id': 1},
            'request_chat': {'request_id': 2, 'chat_is_channel': True},
            'request_managed_bot': {'request_id': 3},
            'request_contact': True,
            'request_location': True,
            'request_poll': {'type': 'quiz'},
            'web_app': {'url': 'https://app.example.com'},
        }


class TestReplyKeyboardMarkup:
    def test_empty_keyboard(self):
        assert ReplyKeyboardMarkup().to_dict() == {'keyboard': []}

    def test_rows_serialize(self):
        markup = ReplyKeyboardMarkup(
            [
                [KeyboardButton('A'), KeyboardButton('B')],
                [KeyboardButton('C')],
            ]
        )

        assert markup.to_dict() == {
            'keyboard': [
                [{'text': 'A'}, {'text': 'B'}],
                [{'text': 'C'}],
            ]
        }

    def test_options_serialize(self):
        markup = ReplyKeyboardMarkup(
            [[KeyboardButton('A')]],
            resize_keyboard=True,
            one_time_keyboard=True,
            input_field_placeholder='Select',
            selective=True,
            is_persistent=True,
            force_reply=True,
        )

        assert markup.to_dict() == {
            'keyboard': [[{'text': 'A'}]],
            'is_persistent': True,
            'resize_keyboard': True,
            'one_time_keyboard': True,
            'input_field_placeholder': 'Select',
            'selective': True,
            'force_reply': True,
        }

    def test_options_omitted_by_default(self):
        markup = ReplyKeyboardMarkup([[KeyboardButton('A')]])

        assert 'resize_keyboard' not in markup.to_dict()
        assert 'one_time_keyboard' not in markup.to_dict()

    def test_from_grid(self):
        markup = ReplyKeyboardMarkup.from_grid(
            [KeyboardButton(str(i)) for i in range(5)],
            columns=2,
        )

        rows = markup.to_dict()['keyboard']
        assert [len(row) for row in rows] == [2, 2, 1]

    def test_from_grid_invalid_columns(self):
        with pytest.raises(ValueError, match='at least 1'):
            ReplyKeyboardMarkup.from_grid([], columns=0)


class TestReplyKeyboardRemove:
    def test_to_dict(self):
        assert ReplyKeyboardRemove().to_dict() == {'remove_keyboard': True}

    def test_selective(self):
        assert ReplyKeyboardRemove(selective=True).to_dict() == {
            'remove_keyboard': True,
            'selective': True,
        }


class TestForceReply:
    def test_to_dict(self):
        assert ForceReply().to_dict() == {'force_reply': True}

    def test_full(self):
        assert ForceReply(
            input_field_placeholder='Answer',
            selective=True,
        ).to_dict() == {
            'force_reply': True,
            'input_field_placeholder': 'Answer',
            'selective': True,
        }
