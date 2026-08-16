# API reference

## VarnaBot

`VarnaBot` ties together the client and the event listeners.

```python
from varna import VarnaBot

bot = VarnaBot(token='YOUR_BOT_TOKEN')
bot.add_listener(MyListener)
await bot.run()
```

- `VarnaBot(token=None, *, client=None, base_url=None, listeners=None)`
- `add_listener(cls)` registers a listener class.
- `process_update(raw_update)` builds a `VarnaUpdate` and dispatches its
  contents.
- `run(*, timeout=10, limit=100)` starts long polling.

## VarnaClient

`VarnaClient` manages network I/O and JSON serialization. It exposes one async
method per Bot API endpoint and returns raw JSON dictionaries.

```python
from varna import VarnaClient

client = VarnaClient('YOUR_BOT_TOKEN')
me = await client.get_me()
await client.send_message(chat_id=123, text='hello')
```

Available convenience methods include:

- `send_message`
- `send_chat_action`
- `answer_callback_query`
- `answer_inline_query`
- `approve_chat_join_request`
- `decline_chat_join_request`
- `edit_message_text`
- `edit_message_reply_markup`
- `edit_message_caption`
- `delete_message`
- `get_me`
- `get_updates`

## Models

Every model wraps the raw JSON dictionary returned by the API and exposes its
fields as attributes.

- `VarnaUpdate`
- `VarnaMessage`
- `VarnaMessageEntity`
- `VarnaMessageEntities`
- `VarnaChat`
- `VarnaUser`
- `VarnaCallbackQuery`
- `VarnaInlineQuery`
- `VarnaChatJoinRequest`
- `VarnaChatAction`

Models such as `VarnaMessage`, `VarnaCallbackQuery` and `VarnaInlineQuery`
also expose outbound helpers (`.reply`, `.answer`, etc.) when a client is
attached.

### Message entities

`VarnaMessage.entities` holds the raw entity dictionaries, while
`VarnaMessage.message_entities` exposes them processed as a
`VarnaMessageEntities` collection of `VarnaMessageEntity` objects.

```python
for entity in message.message_entities:
    print(entity.type, entity.text)

message.message_entities.urls          # ['https://...']
message.message_entities.mentions      # ['ada']
message.message_entities.hashtags      # ['hola']
message.message_entities.commands      # [VarnaCommand(...)]
message.message_entities.of_type('bold')  # list of bold entities
```
