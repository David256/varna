# Events and filters

Varna dispatches updates to listener classes. A listener is any class whose
methods are decorated with `@EventHandler`.

```python
from varna import EventHandler, EventType


class MyListener:
    def __init__(self, bot):
        self.bot = bot

    @EventHandler(EventType.TEXT)
    async def on_text(self, message):
        await message.reply(message.text)
```

Register it with the bot:

```python
bot = VarnaBot(token='TOKEN')
bot.add_listener(MyListener)
```

## Event types

- `EventType.TEXT`
- `EventType.COMMAND`
- `EventType.HASHTAG`
- `EventType.MESSAGE` (matches any message)
- `EventType.CALLBACK_QUERY`
- `EventType.INLINE_QUERY`
- `EventType.CHOSEN_INLINE_RESULT`
- `EventType.PHOTO`, `DOCUMENT`, `VIDEO`, `VIDEO_NOTE`, `ANIMATION`, `AUDIO`, `VOICE`, `STICKER`, `DICE`
- `EventType.NEW_CHAT_MEMBERS`
- `EventType.CHAT_JOIN_REQUEST`
- ... and more.

## Command filters

Use `@FilterForCommand` to run a handler only for a specific command.

```python
from varna import EventHandler, EventType, FilterForCommand


class StartCommand:
    def __init__(self, bot):
        self.bot = bot

    @EventHandler(EventType.COMMAND)
    @FilterForCommand(command='start', alias=['iniciar'])
    async def on_start(self, message):
        await message.reply('Hello!')
```
