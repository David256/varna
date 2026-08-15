"""Telegram update model.

See: https://core.telegram.org/bots/api#update
"""

from typing import Any, Optional

from varna.client import VarnaClient

from .base import VarnaObject
from .callback import VarnaCallback
from .inline import VarnaInline
from .message import VarnaMessage


class VarnaUpdate(VarnaObject):
    """Represents an incoming update."""

    def __init__(
        self,
        data: dict[str, Any],
        client: Optional[VarnaClient] = None,
    ) -> None:
        super().__init__(data)

        # Required field.
        self.update_id: int = data['update_id']

        self.client: Optional[VarnaClient] = client
        self.message: Optional[VarnaMessage] = self._build_message('message')
        self.edited_message: Optional[VarnaMessage] = self._build_message(
            'edited_message'
        )
        self.channel_post: Optional[VarnaMessage] = self._build_message(
            'channel_post'
        )
        self.edited_channel_post: Optional[VarnaMessage] = self._build_message(
            'edited_channel_post'
        )
        self.callback_query: Optional[VarnaCallback] = self._build_callback()
        self.inline_query: Optional[VarnaInline] = self._build_inline_query()

    def _build_message(self, key: str) -> Optional[VarnaMessage]:
        payload = self._raw.get(key)
        if payload is None:
            return None
        return VarnaMessage(payload, client=self.client)

    def _build_callback(self) -> Optional[VarnaCallback]:
        payload = self._raw.get('callback_query')
        if payload is None:
            return None
        return VarnaCallback(payload, client=self.client)

    def _build_inline_query(self) -> Optional[VarnaInline]:
        payload = self._raw.get('inline_query')
        if payload is None:
            return None
        return VarnaInline(payload, client=self.client)

    def messages(self) -> list[VarnaMessage]:
        """Return every message carried by this update."""
        return [
            message
            for message in (
                self.message,
                self.edited_message,
                self.channel_post,
                self.edited_channel_post,
            )
            if message is not None
        ]
