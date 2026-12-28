"""Telegram Bot API object models.

Every class wraps the raw JSON dictionary returned by the API and exposes its
fields as regular attributes. Optional fields default to ``None`` (or ``False``
for boolean flags) when they are absent.

Reference: https://core.telegram.org/bots/api
"""

from .animation import VarnaAnimation
from .audio import VarnaAudio
from .base import VarnaObject
from .bot_command import VarnaBotCommand, VarnaBotCommandScope
from .bot_full_info import VarnaBotFullInfo
from .bot_name import (
    VarnaBotDescription,
    VarnaBotName,
    VarnaBotShortDescription,
)
from .callback_query import VarnaCallbackQuery
from .chat import VarnaChat
from .chat_action import VarnaChatAction
from .chat_full_info import VarnaChatFullInfo
from .chat_invite_link import VarnaChatInviteLink
from .chat_join_request import VarnaChatJoinRequest
from .chat_member import VarnaChatMember
from .chat_photo import VarnaChatPhoto
from .chosen_inline_result import VarnaChosenInlineResult
from .document import VarnaDocument
from .file import VarnaFile
from .inline_query import (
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
    InlineQueryResultsButton,
    InlineQueryResultVenue,
    InlineQueryResultVideo,
    InlineQueryResultVoice,
    VarnaInlineQuery,
)
from .input_media import (
    InputMedia,
    InputMediaAudio,
    InputMediaDocument,
    InputMediaLivePhoto,
    InputMediaPhoto,
    InputMediaVideo,
)
from .input_profile_photo import (
    InputProfilePhoto,
    InputProfilePhotoAnimated,
    InputProfilePhotoStatic,
)
from .keyboard import (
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
from .mask_position import VarnaMaskPosition
from .message import VarnaMessage
from .message_entity import VarnaMessageEntities, VarnaMessageEntity
from .photo import VarnaPhotoSize
from .reaction import (
    VarnaReactionType,
    VarnaReactionTypeCustomEmoji,
    VarnaReactionTypeEmoji,
    VarnaReactionTypePaid,
    custom_emoji_reaction,
    emoji_reaction,
    paid_reaction,
)
from .sticker import VarnaSticker
from .sticker_set import VarnaInputSticker, VarnaStickerSet
from .update import VarnaUpdate
from .user import VarnaUser
from .video import VarnaVideo
from .voice import VarnaVoice

__all__ = [
    'ForceReply',
    'InlineKeyboardBuilder',
    'InlineKeyboardButton',
    'InlineKeyboardMarkup',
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
    'InputMedia',
    'InputMediaAudio',
    'InputMediaDocument',
    'InputMediaLivePhoto',
    'InputMediaPhoto',
    'InputMediaVideo',
    'InputProfilePhoto',
    'InputProfilePhotoAnimated',
    'InputProfilePhotoStatic',
    'KeyboardButton',
    'ReplyKeyboardMarkup',
    'ReplyKeyboardRemove',
    'VarnaAnimation',
    'VarnaAudio',
    'VarnaBotCommand',
    'VarnaBotCommandScope',
    'VarnaBotDescription',
    'VarnaBotFullInfo',
    'VarnaBotName',
    'VarnaBotShortDescription',
    'VarnaCallbackQuery',
    'VarnaChat',
    'VarnaChatAction',
    'VarnaChatFullInfo',
    'VarnaChatInviteLink',
    'VarnaChatJoinRequest',
    'VarnaChatMember',
    'VarnaChatPhoto',
    'VarnaChosenInlineResult',
    'VarnaDocument',
    'VarnaFile',
    'VarnaInlineQuery',
    'VarnaInputSticker',
    'VarnaMaskPosition',
    'VarnaMessage',
    'VarnaMessageEntities',
    'VarnaMessageEntity',
    'VarnaObject',
    'VarnaPhotoSize',
    'VarnaReactionType',
    'VarnaReactionTypeCustomEmoji',
    'VarnaReactionTypeEmoji',
    'VarnaReactionTypePaid',
    'VarnaSticker',
    'VarnaStickerSet',
    'VarnaUpdate',
    'VarnaUser',
    'VarnaVideo',
    'VarnaVoice',
    'button',
    'custom_emoji_reaction',
    'emoji_reaction',
    'keyboard',
    'paid_reaction',
]
