"""Telegram Bot API object models.

Every class wraps the raw JSON dictionary returned by the API and exposes its
fields as regular attributes. Optional fields default to ``None`` (or ``False``
for boolean flags) when they are absent.

Reference: https://core.telegram.org/bots/api
"""

from .base import VarnaObject
from .callback import VarnaCallback
from .chat import VarnaChat
from .chat_action import VarnaChatAction
from .inline import (
    InlineQueryResult,
    InlineQueryResultArticle,
    InlineQueryResultAudio,
    InlineQueryResultCachedAudio,
    InlineQueryResultCachedDocument,
    InlineQueryResultCachedGif,
    InlineQueryResultCachedMpeg4Gif,
    InlineQueryResultCachedPhoto,
    InlineQueryResultCachedSticker,
    InlineQueryResultCachedVideo,
    InlineQueryResultCachedVoice,
    InlineQueryResultContact,
    InlineQueryResultDocument,
    InlineQueryResultGame,
    InlineQueryResultGif,
    InlineQueryResultLocation,
    InlineQueryResultMpeg4Gif,
    InlineQueryResultPhoto,
    InlineQueryResultVenue,
    InlineQueryResultVideo,
    InlineQueryResultVoice,
    InlineQueryResultsButton,
    VarnaInline,
)
from .keyboard import (
    InlineKeyboardBuilder,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    button,
    keyboard,
)
from .message import VarnaMessage
from .update import VarnaUpdate
from .user import VarnaUser

__all__ = [
    'VarnaObject',
    'VarnaUser',
    'VarnaChat',
    'VarnaChatAction',
    'VarnaMessage',
    'VarnaCallback',
    'VarnaUpdate',
    'VarnaInline',
    'InlineQueryResult',
    'InlineQueryResultArticle',
    'InlineQueryResultAudio',
    'InlineQueryResultCachedAudio',
    'InlineQueryResultCachedDocument',
    'InlineQueryResultCachedGif',
    'InlineQueryResultCachedMpeg4Gif',
    'InlineQueryResultCachedPhoto',
    'InlineQueryResultCachedSticker',
    'InlineQueryResultCachedVideo',
    'InlineQueryResultCachedVoice',
    'InlineQueryResultContact',
    'InlineQueryResultDocument',
    'InlineQueryResultGame',
    'InlineQueryResultGif',
    'InlineQueryResultLocation',
    'InlineQueryResultMpeg4Gif',
    'InlineQueryResultPhoto',
    'InlineQueryResultVenue',
    'InlineQueryResultVideo',
    'InlineQueryResultVoice',
    'InlineQueryResultsButton',
    'InlineKeyboardButton',
    'InlineKeyboardMarkup',
    'InlineKeyboardBuilder',
    'button',
    'keyboard',
]
