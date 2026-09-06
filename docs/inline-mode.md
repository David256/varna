# Inline mode

Varna can receive and answer Telegram inline queries.

## Receiving inline queries

```python
from varna import EventHandler, EventType


class SearchListener:
    def __init__(self, bot):
        self.bot = bot

    @EventHandler(EventType.INLINE_QUERY)
    async def on_inline_query(self, inline_query):
        results = [build_article_result(inline_query.query)]
        await inline_query.answer(results)
```

`VarnaInlineQuery` exposes:

- `id`
- `from_user` (a `VarnaUser`)
- `query`
- `offset`
- `chat_type`
- `location`
- `answer(results, *, cache_time=None, is_personal=None, next_offset=None, button=None)`

## Chosen inline results

When a user taps an inline result and it is sent to their chat partner,
Telegram delivers a `chosen_inline_result` update. Listen for it with
`EventType.CHOSEN_INLINE_RESULT`:

```python
from varna import EventHandler, EventType


class ChosenListener:
    def __init__(self, bot):
        self.bot = bot

    @EventHandler(EventType.CHOSEN_INLINE_RESULT)
    async def on_chosen_inline_result(self, chosen_inline_result):
        print(chosen_inline_result.result_id)
        print(chosen_inline_result.query)
```

`VarnaChosenInlineResult` exposes:

- `result_id`
- `from_user` (a `VarnaUser`)
- `query`
- `location`
- `inline_message_id`

Unlike `VarnaInlineQuery`, there is no method to answer it: it is a
notification only.

## Inline query results

Varna provides a class for every Telegram inline query result type:

- `InlineQueryResultArticle`
- `InlineQueryResultPhoto`, `InlineQueryResultGif`, `InlineQueryResultMpeg4Gif`
- `InlineQueryResultVideo`, `InlineQueryResultAudio`, `InlineQueryResultVoice`
- `InlineQueryResultDocument`, `InlineQueryResultLocation`
- `InlineQueryResultVenue`, `InlineQueryResultContact`, `InlineQueryResultGame`
- `InlineQueryResultCachedPhoto`, `InlineQueryResultCachedGif`
- `InlineQueryResultCachedMpeg4Gif`, `InlineQueryResultCachedVideo`
- `InlineQueryResultCachedAudio`, `InlineQueryResultCachedVoice`
- `InlineQueryResultCachedDocument`, `InlineQueryResultCachedSticker`

All result classes implement `to_dict()`.

```python
from varna import InlineQueryResultArticle

result = InlineQueryResultArticle(
    'unique-id',
    'Title',
    {'message_text': 'Hello from Varna'},
)
```

## Answer buttons

Use `InlineQueryResultsButton` for the `button` parameter.

```python
from varna import InlineQueryResultsButton

button = InlineQueryResultsButton('Start', start_parameter='welcome')
await inline_query.answer(results, button=button)
```
