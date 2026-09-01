"""Telegram chat action helper.

A chat action tells Telegram to show a status (e.g. "typing…") to the user
while the bot prepares its response.

Reference: https://core.telegram.org/bots/api#sendchataction
"""

from __future__ import annotations

from typing import Optional

from varna.client import ChatIdOrUsername, VarnaClient


class VarnaChatAction:
    """Send a chat action on behalf of the bot.

    Instances are bound to a chat and a client, e.g. via
    :attr:`VarnaMessage.action`.
    """

    TYPING = 'typing'
    UPLOAD_PHOTO = 'upload_photo'
    RECORD_VIDEO = 'record_video'
    UPLOAD_VIDEO = 'upload_video'
    RECORD_VOICE = 'record_voice'
    UPLOAD_VOICE = 'upload_voice'
    UPLOAD_DOCUMENT = 'upload_document'
    CHOOSE_STICKER = 'choose_sticker'
    FIND_LOCATION = 'find_location'
    RECORD_VIDEO_NOTE = 'record_video_note'
    UPLOAD_VIDEO_NOTE = 'upload_video_note'

    ALL = (
        TYPING,
        UPLOAD_PHOTO,
        RECORD_VIDEO,
        UPLOAD_VIDEO,
        RECORD_VOICE,
        UPLOAD_VOICE,
        UPLOAD_DOCUMENT,
        CHOOSE_STICKER,
        FIND_LOCATION,
        RECORD_VIDEO_NOTE,
        UPLOAD_VIDEO_NOTE,
    )

    def __init__(
        self,
        chat_id: ChatIdOrUsername,
        client: Optional[VarnaClient] = None,
    ) -> None:
        self.chat_id = chat_id
        self.client = client

    async def send(self, action: str) -> bool:
        """Broadcast ``action`` in the bound chat.

        Raises:
            RuntimeError: If this helper has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot send chat action: this VarnaChatAction has no client attached'
            )

        return await self.client.send_chat_action(self.chat_id, action)

    async def typing(self) -> bool:
        """Show the "typing" status."""
        return await self.send(self.TYPING)

    async def upload_photo(self) -> bool:
        """Show the "uploading a photo" status."""
        return await self.send(self.UPLOAD_PHOTO)

    async def uploading_photo(self) -> bool:
        """Alias for :meth:`upload_photo`."""
        return await self.upload_photo()

    async def record_video(self) -> bool:
        """Show the "recording a video" status."""
        return await self.send(self.RECORD_VIDEO)

    async def recording_video(self) -> bool:
        """Alias for :meth:`record_video`."""
        return await self.record_video()

    async def upload_video(self) -> bool:
        """Show the "uploading a video" status."""
        return await self.send(self.UPLOAD_VIDEO)

    async def uploading_video(self) -> bool:
        """Alias for :meth:`upload_video`."""
        return await self.upload_video()

    async def record_voice(self) -> bool:
        """Show the "recording a voice note" status."""
        return await self.send(self.RECORD_VOICE)

    async def recording_voice(self) -> bool:
        """Alias for :meth:`record_voice`."""
        return await self.record_voice()

    async def upload_voice(self) -> bool:
        """Show the "uploading a voice note" status."""
        return await self.send(self.UPLOAD_VOICE)

    async def uploading_voice(self) -> bool:
        """Alias for :meth:`upload_voice`."""
        return await self.upload_voice()

    async def upload_document(self) -> bool:
        """Show the "uploading a document" status."""
        return await self.send(self.UPLOAD_DOCUMENT)

    async def uploading_document(self) -> bool:
        """Alias for :meth:`upload_document`."""
        return await self.upload_document()

    async def choose_sticker(self) -> bool:
        """Show the "choosing a sticker" status."""
        return await self.send(self.CHOOSE_STICKER)

    async def choosing_sticker(self) -> bool:
        """Alias for :meth:`choose_sticker`."""
        return await self.choose_sticker()

    async def find_location(self) -> bool:
        """Show the "finding a location" status."""
        return await self.send(self.FIND_LOCATION)

    async def finding_location(self) -> bool:
        """Alias for :meth:`find_location`."""
        return await self.find_location()

    async def record_video_note(self) -> bool:
        """Show the "recording a video note" status."""
        return await self.send(self.RECORD_VIDEO_NOTE)

    async def recording_video_note(self) -> bool:
        """Alias for :meth:`record_video_note`."""
        return await self.record_video_note()

    async def upload_video_note(self) -> bool:
        """Show the "uploading a video note" status."""
        return await self.send(self.UPLOAD_VIDEO_NOTE)

    async def uploading_video_note(self) -> bool:
        """Alias for :meth:`upload_video_note`."""
        return await self.upload_video_note()
