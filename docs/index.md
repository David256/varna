# Varna

Python implementation for the Telegram Bot API (asynchronous).

Varna provides a small, standard-library-only client and a listener-based bot
that dispatches Telegram updates to decorated methods.

## Features

- Asynchronous, standard-library-only HTTP client.
- Listener classes registered with `@EventHandler`.
- Built-in filters such as `@FilterForCommand`.
- Models for messages, chats, users, callback queries, inline queries and
  chat join requests.
- Photo, document, audio, video, voice note, GIF (animation) and sticker
  upload (by `file_id`, URL, or local file) and file download helpers.
- Bot command menu helpers with global, chat, group and member scopes.
- Chat and member helpers (`get_chat`, `get_chat_administrators`,
  `get_chat_member_count`, `get_chat_member`, and
  `get_user_personal_chat_messages`), plus per-user membership checks via
  `VarnaUser.get_chat_member` and `VarnaUser.is_admin`/`is_creator`/
  `is_member`.
- Ephemeral message support: ephemeral commands, private group replies, and
  edit/delete helpers for ephemeral messages.
- Inline and reply keyboard helpers (inline keyboard, reply keyboard,
  keyboard removal, and force-reply), plus inline query result helpers.
- Offline-friendly models that can be parsed without touching the network.

## Installation

```bash
pip install .
```

## Quick start

```python
import asyncio

from varna import EventHandler, EventType, VarnaBot


class Welcome:
    def __init__(self, bot):
        self.bot = bot

    @EventHandler(EventType.TEXT)
    async def on_text(self, message):
        await message.reply(f'You said: {message.text}')


async def main():
    bot = VarnaBot(token='YOUR_BOT_TOKEN')
    bot.add_listener(Welcome)
    await bot.run()


asyncio.run(main())
```

## Documentation index

- [API reference](api.md)
- [Events and filters](events.md)
- [Inline mode](inline-mode.md)
- [Examples](examples.md)
