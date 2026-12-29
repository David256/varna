import enum
from collections.abc import Callable, Coroutine
from typing import TYPE_CHECKING, Any

from varna.models import (
    VarnaCallbackQuery,
    VarnaChatJoinRequest,
    VarnaChosenInlineResult,
    VarnaInlineQuery,
    VarnaMessage,
)

if TYPE_CHECKING:
    from varna.bot import VarnaBot


MessageHandlerType = Callable[[VarnaMessage], Coroutine[Any, Any, None]]
CallbackQueryHandlerType = Callable[
    [VarnaCallbackQuery], Coroutine[Any, Any, None]
]
InlineQueryHandlerType = Callable[
    [VarnaInlineQuery], Coroutine[Any, Any, None]
]
ChosenInlineResultHandlerType = Callable[
    [VarnaChosenInlineResult], Coroutine[Any, Any, None]
]
ChatJoinRequestHandlerType = Callable[
    [VarnaChatJoinRequest], Coroutine[Any, Any, None]
]

EventHandlerMethodType = (
    MessageHandlerType
    | CallbackQueryHandlerType
    | InlineQueryHandlerType
    | ChosenInlineResultHandlerType
    | ChatJoinRequestHandlerType
    | Callable[
        [
            VarnaMessage
            | VarnaCallbackQuery
            | VarnaInlineQuery
            | VarnaChosenInlineResult
            | VarnaChatJoinRequest
        ],
        Coroutine[Any, Any, None],
    ]
)


class EventType(enum.Enum):
    """Event type"""

    TEXT = 'TEXT'
    COMMAND = 'COMMAND'
    HASHTAG = 'HASHTAG'
    WEB_APP_DATA = 'WEB_APP_DATA'
    SUCCESSFUL_PAYMENT = 'SUCCESSFUL_PAYMENT'
    REFUNDED_PAYMENT = 'REFUNDED_PAYMENT'
    PRE_CHECKOUT_QUERY = 'PRE_CHECKOUT_QUERY'
    CALLBACK_QUERY = 'CALLBACK_QUERY'
    PHOTO = 'PHOTO'
    DOCUMENT = 'DOCUMENT'
    VIDEO = 'VIDEO'
    VIDEO_NOTE = 'VIDEO_NOTE'
    AUDIO = 'AUDIO'
    VOICE = 'VOICE'
    ANIMATION = 'ANIMATION'
    STICKER = 'STICKER'
    DICE = 'DICE'
    NEW_CHAT_MEMBERS = 'NEW_CHAT_MEMBERS'
    INLINE_QUERY = 'INLINE_QUERY'
    CHOSEN_INLINE_RESULT = 'CHOSEN_INLINE_RESULT'
    CHAT_JOIN_REQUEST = 'CHAT_JOIN_REQUEST'
    MESSAGE = 'MESSAGE'


class EventListener:
    """Event listener"""

    EVENT_TYPE_PROPERTY = '__event_type'

    def __init__(self, varna: 'VarnaBot') -> None:
        self.bot = varna
        # Backward-compatible alias. New code should use ``self.bot``.
        self.varna = varna
        self.listeners: dict[EventType, dict[str, EventHandlerMethodType]] = {
            EventType.TEXT: {},
            EventType.COMMAND: {},
            EventType.HASHTAG: {},
            EventType.WEB_APP_DATA: {},
            EventType.SUCCESSFUL_PAYMENT: {},
            EventType.REFUNDED_PAYMENT: {},
            EventType.PRE_CHECKOUT_QUERY: {},
            EventType.PHOTO: {},
            EventType.DOCUMENT: {},
            EventType.VIDEO: {},
            EventType.VIDEO_NOTE: {},
            EventType.CALLBACK_QUERY: {},
            EventType.AUDIO: {},
            EventType.VOICE: {},
            EventType.ANIMATION: {},
            EventType.STICKER: {},
            EventType.DICE: {},
            EventType.NEW_CHAT_MEMBERS: {},
            EventType.INLINE_QUERY: {},
            EventType.CHOSEN_INLINE_RESULT: {},
            EventType.CHAT_JOIN_REQUEST: {},
            EventType.MESSAGE: {},
        }

    def register_listener(self, cls: type[Any]) -> None:
        """Register listener class"""
        instance = cls(self.bot)
        for name in dir(instance):
            method: EventHandlerMethodType = getattr(instance, name)
            if hasattr(method, EventListener.EVENT_TYPE_PROPERTY):
                event_type: tuple[EventType, ...] = getattr(
                    method,
                    EventListener.EVENT_TYPE_PROPERTY,
                )
                key = f'{cls.__name__}.{method.__name__}'
                # self.listeners[event_type][cls.__name__] = method
                for each in event_type:
                    self.listeners[each][key] = method

    def register_handler(
        self,
        method: EventHandlerMethodType,
        *event_types: EventType,
        prefix: str | None = None,
    ) -> None:
        """Register a single handler method for the given event types.

        Unlike :meth:`register_listener`, which scans a listener class for
        decorated methods, this registers one callable directly.

        Prefer using :meth:`register_listener` over this method.

        Args:
            method: The async handler to register.
            *event_types: One or more :class:`EventType` values the handler
                should respond to.
            prefix: Optional prefix for the registration key. When provided
                it is prepended to the generated key (separated by a dot).
        """
        owner = getattr(method, '__self__', None)
        if owner is not None:
            key = f'{type(owner).__name__}.{method.__name__}'
        else:
            key = method.__name__

        if prefix:
            key = f'{prefix}.{key}'

        for event_type in event_types:
            self.listeners[event_type][key] = method


class EventHandler:
    """Event handler"""

    def __init__(self, *event_type: EventType) -> None:
        """Set values"""
        self.type = event_type

    def __call__(
        self,
        function: Callable[..., Coroutine[Any, Any, None]],
    ) -> Callable[..., Coroutine[Any, Any, None]]:
        """Register the function"""
        setattr(function, EventListener.EVENT_TYPE_PROPERTY, self.type)
        return function
