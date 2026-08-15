# Varna

Varna is an asynchronous Python implementation of the Telegram Bot API.

See [README.md](README.md) for a quick overview and [docs/index.md](docs/index.md)
for the user-facing documentation.

## References

Always consult the official Telegram documentation when implementing API
features:

- https://core.telegram.org/bots/api
- https://core.telegram.org/bots/
- https://core.telegram.org/bots/faq

## Architecture

The project is split into small, focused modules:

- `client.py` — `VarnaClient`, the HTTP client. It performs all network I/O
  and JSON (de)serialization.
- `bot.py` — `VarnaBot`, the main bot. It owns a `VarnaClient` and dispatches
  incoming updates to registered listeners.
- `event.py` — the event system: `EventType`, `EventHandler`, and
  `EventListener`.
- `filters.py` — built-in filters such as `FilterForCommand`.
- `command.py` — `VarnaCommand`, command parsing from message text.
- `models/` — Telegram object models (`VarnaMessage`, `VarnaUser`,
  `VarnaChat`, `VarnaUpdate`, `VarnaCallbackQuery`, `VarnaInlineQuery`, etc.).
- `docs.py` — helpers that let other packages read the bundled documentation.

## Bot lifecycle

`VarnaBot` must expose an `async def run(self)` method that starts long
polling. It creates a `VarnaClient` from a token (or accepts an existing
client) and polls updates forever.

Example:

```python
bot = VarnaBot(token="YOUR_BOT_TOKEN")
bot.add_listener(WelcomeListener)
await bot.run()
```

## Listeners and events

A listener is any class whose methods are decorated with `@EventHandler`.
The decorator stores the requested `EventType` values on the method so
`EventListener` can discover them when the class is registered.

`EventType` is an enum. Each update type has a corresponding member, such as
`TEXT`, `COMMAND`, `HASHTAG`, `CALLBACK_QUERY`, `INLINE_QUERY`, `PHOTO`, etc.

When `VarnaBot` receives an update, it must:

1. Build the appropriate model object (`VarnaMessage`,
   `VarnaCallbackQuery`, `VarnaInlineQuery`, etc.).
2. Find every registered listener for that event type.
3. Pass the model object to each matching handler.

Example listener:

```python
class WelcomeCommand:
    def __init__(self, varna: "VarnaBot"):
        self.varna = varna

    @EventHandler(EventType.COMMAND)
    @FilterForCommand(command="start", alias=["iniciar"])
    async def on_start(self, message: VarnaMessage) -> None:
        # Do something.
        pass
```

## Filters

`filters.py` defines built-in filters. Filters are decorators that wrap a
listener method and only call it when a condition is met.

`FilterForCommand` runs the handler only when `message.command` matches the
configured command or one of its aliases.

New filters should follow the same decorator pattern and be added to
`filters.py`.

## Models

All model classes wrap the raw JSON dictionary returned by the API and expose
its fields as attributes.

- `VarnaMessage` is built from a `message` (or edited/channel post) update.
  It must expose:
  - `message_id`, `date`, `chat`, `from_user`
  - `text`, `entities`, `command` (a parsed `VarnaCommand` when applicable)
  - `urls` — a dynamic property that extracts URL entities from `text`
  - `.reply(text)` — replies in the message chat
  - `.send_text(text)` — sends a message without replying
- `VarnaCommand` parses the command name, aliases, arguments, and the raw
  text after the command.
- `VarnaCallbackQuery` models a `callback_query` update and can answer it.
- `VarnaInlineQuery` models an `inline_query` update and can answer it with a
  list of inline results.

## Naming conventions

Use the Telegram Bot API names for classes and objects:

- Use `VarnaCallbackQuery` (not `VarnaCallback`).
- Use `VarnaInlineQuery` (not `VarnaInline`).
- Use `callback_query` and `inline_query` for attributes, parameters, and
  local variables.

## Documentation

All new functions, changes, and improvements must update the documentation in
`./docs`.

Other packages can read the bundled documentation through the helpers exported
by Varna:

```python
from varna import docs_path, list_docs, read_doc
```

## Tests

All offline parsing logic must have tests. Keep network access out of tests;
use fake clients or mocked HTTP when needed.

Run the test suite with:

```bash
pytest
```
