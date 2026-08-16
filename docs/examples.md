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
