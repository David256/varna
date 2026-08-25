# Examples

## Echo bot

```python
import asyncio

from varna import EventHandler, EventType, VarnaBot


class Echo:
    def __init__(self, varna):
        self.varna = varna

    @EventHandler(EventType.TEXT)
    async def on_text(self, message):
        await message.reply(message.text)


async def main():
    bot = VarnaBot(token='YOUR_BOT_TOKEN')
    bot.add_listener(Echo)
    await bot.run()


asyncio.run(main())
```

## Start command

```python
from varna import EventHandler, EventType, FilterForCommand


class Start:
    def __init__(self, varna):
        self.varna = varna

    @EventHandler(EventType.COMMAND)
    @FilterForCommand(command='start')
    async def on_start(self, message):
        await message.reply('Welcome!')
```

## Ephemeral command

Mark a command as ephemeral in the bot's menu and reply privately to the
user who sent it. The reply is invisible to every other chat member.

```python
from varna import EventHandler, EventType, FilterForCommand, VarnaBotCommand


class Secret:
    def __init__(self, varna):
        self.varna = varna

    @EventHandler(EventType.COMMAND)
    @FilterForCommand(command='secret')
    async def on_secret(self, message):
        if message.is_ephemeral:
            await message.reply_ephemeral('Only you can see this')
        else:
            await message.reply('Send this from the chat menu as an ephemeral command')


async def main():
    bot = VarnaBot(token='YOUR_BOT_TOKEN')
    bot.add_listener(Secret)
    await bot.set_my_commands(
        [VarnaBotCommand('secret', 'Talk privately', is_ephemeral=True)]
    )
    await bot.run()
```

## Inline search

```python
from varna import (
    EventHandler,
    EventType,
    InlineQueryResultArticle,
)


class Search:
    def __init__(self, varna):
        self.varna = varna

    @EventHandler(EventType.INLINE_QUERY)
    async def on_inline_query(self, inline_query):
        results = [
            InlineQueryResultArticle(
                'result-1',
                inline_query.query,
                {'message_text': inline_query.query},
            )
        ]
        await inline_query.answer(results)
```

## Photo echo

```python
from varna import EventHandler, EventType


class PhotoEcho:
    def __init__(self, varna):
        self.varna = varna

    @EventHandler(EventType.PHOTO)
    async def on_photo(self, message):
        # ``message.photo`` holds every available PhotoSize.
        largest = message.largest_photo
        await message.reply_photo(largest.file_id)
```

To upload a local file, use `InputFile`:

```python
from varna import InputFile

await client.send_photo(
    chat_id=123,
    photo=InputFile('/tmp/photo.jpg'),
    caption='Hello from disk',
)
```

## Programmatic documentation access

The documentation shipped with Varna can be read by other packages:

```python
from varna import list_docs, read_doc

for name in list_docs():
    print(name.name)

content = read_doc('index.md')
```
