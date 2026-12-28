# API reference

## VarnaBot

`VarnaBot` is the high-level facade of the library. It ties together the
low-level client and the event listeners, and it is the recommended API for
applications: it accepts and returns `Varna*` model objects wherever possible.

The low-level `VarnaClient` remains available as `bot.client` for advanced use.

```python
from varna import VarnaBot

bot = VarnaBot(token='YOUR_BOT_TOKEN')
bot.add_listener(MyListener)
await bot.run()
```

Listeners receive the bot as their first constructor argument and should keep
it as `self.bot`:

```python
class MyListener:
    def __init__(self, bot):
        self.bot = bot
```

- `VarnaBot(token=None, *, client=None, base_url=None, listeners=None)`
- `add_listener(cls)` registers a listener class.
- `process_update(raw_update)` builds a `VarnaUpdate` and dispatches its
  contents.
- `run(*, timeout=10, limit=100, drop_pending_updates=False)` starts long
  polling. Pass `drop_pending_updates=True` to discard updates queued from
  previous runs (for example stale callback queries) before polling.

High-level methods (each mirrors a Bot API endpoint and returns model objects):

- `send_message`, `send_photo`, `send_document`, `send_audio`, `send_video`,
  `send_animation`, `send_voice`, `send_sticker` → `VarnaMessage`
- `send_media_group` → `list[VarnaMessage]`
- `edit_message_text`, `edit_message_caption`, `edit_message_reply_markup` →
  `VarnaMessage`
- `delete_message`, `set_message_reaction` → `bool`
- `send_chat_action` → `bool`
- `answer_callback_query`, `answer_inline_query` → `bool`
- `approve_chat_join_request`, `decline_chat_join_request` → `bool`
- `get_me` → `VarnaBotFullInfo`
- `get_file` → `VarnaFile`; `download_file` → `bytes`
- `get_chat` → `VarnaChatFullInfo`
- `create_chat_invite_link`, `edit_chat_invite_link`,
  `revoke_chat_invite_link` → `VarnaChatInviteLink`
- `get_chat_administrators` → `list[VarnaChatMember]`
- `get_chat_member` → `VarnaChatMember`; `get_chat_member_count` → `int`
- `get_user_personal_chat_messages` → `list[VarnaMessage]`
- `set_my_commands`, `delete_my_commands` → `bool`
- `get_my_commands` → `list[VarnaBotCommand]`
- sticker set helpers: `get_sticker_set` → `VarnaStickerSet`;
  `get_custom_emoji_stickers` → `list[VarnaSticker]`;
  `upload_sticker_file` → `VarnaFile`; `create_new_sticker_set`,
  `add_sticker_to_set`, `set_sticker_position_in_set`,
  `delete_sticker_from_set`, `replace_sticker_in_set`,
  `set_sticker_emoji_list`, `set_sticker_keywords`,
  `set_sticker_mask_position`, `set_sticker_set_title`,
  `set_sticker_set_thumbnail`, `set_custom_emoji_sticker_set_thumbnail`,
  `delete_sticker_set` → `bool`
- ephemeral helpers: `edit_ephemeral_message_text`,
  `edit_ephemeral_message_media`, `edit_ephemeral_message_caption`,
  `edit_ephemeral_message_reply_markup`, `delete_ephemeral_message` → `bool`

## VarnaClient

`VarnaClient` is the low-level transport layer. It manages network I/O and
JSON/multipart serialization, exposes one async method per Bot API endpoint and
returns raw JSON dictionaries. Most applications should use `VarnaBot`
instead; `bot.client` keeps the client available for advanced use.

```python
from varna import VarnaClient

client = VarnaClient('YOUR_BOT_TOKEN')
me = await client.get_me()
await client.send_message(chat_id=123, text='hello')
```

Available convenience methods include:

- `send_message`
- `send_photo`
- `send_document`
- `send_audio`
- `send_video`
- `send_animation`
- `send_voice`
- `send_sticker`
- `send_media_group`
- `get_sticker_set`
- `get_custom_emoji_stickers`
- `upload_sticker_file`
- `create_new_sticker_set`
- `add_sticker_to_set`
- `set_sticker_position_in_set`
- `delete_sticker_from_set`
- `replace_sticker_in_set`
- `set_sticker_emoji_list`
- `set_sticker_keywords`
- `set_sticker_mask_position`
- `set_sticker_set_title`
- `set_sticker_set_thumbnail`
- `set_custom_emoji_sticker_set_thumbnail`
- `delete_sticker_set`
- `send_chat_action`
- `answer_callback_query`
- `answer_inline_query`
- `approve_chat_join_request`
- `decline_chat_join_request`
- `edit_message_text`
- `edit_message_reply_markup`
- `edit_message_caption`
- `delete_message`
- `set_message_reaction`
- `edit_ephemeral_message_text`
- `edit_ephemeral_message_media`
- `edit_ephemeral_message_caption`
- `edit_ephemeral_message_reply_markup`
- `delete_ephemeral_message`
- `get_me`
- `get_updates`
- `get_file`
- `download_file`
- `get_chat`
- `create_chat_invite_link`
- `edit_chat_invite_link`
- `revoke_chat_invite_link`
- `get_chat_administrators`
- `get_chat_member_count`
- `get_chat_member`
- `get_user_personal_chat_messages`
- `set_my_commands`
- `delete_my_commands`
- `get_my_commands`

### Sending and downloading files

Use `send_photo` to send a photo by `file_id`, URL, or by uploading an image.
Uploads are encoded automatically as `multipart/form-data`. In addition to an
`InputFile`, `send_photo` accepts raw `bytes`/`bytearray` and Pillow images:

```python
from varna import InputFile

await client.send_photo(chat_id=123, photo='AgAC...')
await client.send_photo(chat_id=123, photo='https://example.com/photo.jpg')
await client.send_photo(chat_id=123, photo=InputFile('/tmp/photo.jpg'))
await client.send_photo(chat_id=123, photo=open('/tmp/photo.jpg', 'rb').read())

from PIL import Image

image = Image.open('/tmp/photo.jpg')
await client.send_photo(chat_id=123, photo=image)
```

Pillow is a project dependency. Pillow images are converted to RGB and encoded
as JPEG (quality 95 by default). To control the JPEG quality, use
`to_input_file`:

```python
from varna import to_input_file

await client.send_photo(
    chat_id=123,
    photo=to_input_file(image, quality=80),
)
```

`send_photo` accepts every optional parameter documented by the Bot API
(`caption`, `parse_mode`, `caption_entities`, `has_spoiler`,
`disable_notification`, `protect_content`, `reply_parameters`,
`reply_markup`, and more).

To download a file, request its information with `get_file` and then pass the
returned `file_path` to `download_file`:

```python
file = await client.get_file(file_id)
contents = await client.download_file(file['file_path'])
```

`InputFile` wraps a filesystem path, raw `bytes`, or a binary file-like
object and exposes the `filename` and `content_type` sent to Telegram.

`send_document` works the same way for general files and also accepts a
`thumbnail`:

```python
await client.send_document(
    chat_id=123,
    document=InputFile('/tmp/report.pdf'),
    thumbnail=InputFile('/tmp/cover.jpg'),
    caption='Monthly report',
)
```

`send_audio` sends audio files for the music player and accepts the same
options plus `duration`, `performer`, `title` and `thumbnail`:

```python
await client.send_audio(
    chat_id=123,
    audio=InputFile('/tmp/song.mp3'),
    title='My Song',
    performer='My Band',
    duration=180,
)
```

`send_video` sends video files and accepts `duration`, `width`, `height`,
`thumbnail`, `cover`, `start_timestamp`, `supports_streaming`,
`has_spoiler` and the common caption/notification options:

```python
await client.send_video(
    chat_id=123,
    video=InputFile('/tmp/movie.mp4'),
    thumbnail=InputFile('/tmp/cover.jpg'),
    caption='Trailer',
    supports_streaming=True,
)
```

`send_animation` sends animation files (GIF or H.264/MPEG-4 AVC video) and
accepts `duration`, `width`, `height`, `thumbnail`, `has_spoiler` and the
common caption/notification options:

```python
await client.send_animation(
    chat_id=123,
    animation=InputFile('/tmp/cat.gif'),
    caption='Meow',
)
```

`send_voice` sends voice notes and accepts `duration` plus the common
caption/notification options:

```python
await client.send_voice(
    chat_id=123,
    voice=InputFile('/tmp/note.ogg'),
    duration=12,
)
```

`send_sticker` sends static `.WEBP`, animated `.TGS`, or video `.WEBM`
stickers. It accepts `emoji` (for newly uploaded stickers) plus the common
notification options:

```python
await client.send_sticker(chat_id=123, sticker='CAACAgIAAxkBAA...')
await client.send_sticker(
    chat_id=123,
    sticker=InputFile('/tmp/sticker.webp'),
    emoji='👍',
)
```

### Bot command menu

Use `set_my_commands` to define the commands shown in the bot's menu. The
commands apply to everyone by default, or to a specific scope such as a chat:

```python
from varna import VarnaBotCommand, VarnaBotCommandScope

commands = [
    VarnaBotCommand('start', 'Start the bot'),
    VarnaBotCommand('help', 'Show help'),
]

# For everyone (default scope).
await client.set_my_commands(commands)

# Only for one chat.
await client.set_my_commands(
    commands,
    scope=VarnaBotCommandScope.chat(-100123),
    language_code='en',
)
```

`VarnaBotCommandScope` also provides `all_private_chats()`,
`all_group_chats()`, `all_chat_administrators()`, `chat_administrators()`
and `chat_member()`. `VarnaBot` exposes `set_my_commands`,
`delete_my_commands` and `get_my_commands` as shortcuts that delegate to its
client.

### Chats and members

Use the chat methods to inspect a chat and its members. The client returns
raw JSON dictionaries, while `VarnaBot` exposes the same methods and wraps
the responses in models:

```python
from varna import VarnaBot

bot = VarnaBot(token='YOUR_BOT_TOKEN')

chat = await bot.get_chat(-100123)
print(chat.title, chat.type)

admins = await bot.get_chat_administrators(-100123)
for member in admins:
    print(member.user.full_name, member.status)

count = await bot.get_chat_member_count(-100123)
print('members:', count)

member = await bot.get_chat_member(-100123, 42)
print(member.status, member.is_administrator)

messages = await bot.get_user_personal_chat_messages(42, 20)
for message in messages:
    print(message.text)
```

Use `create_chat_invite_link` to create an additional invite link,
`edit_chat_invite_link` to change one, and `revoke_chat_invite_link` to
revoke one created by the bot. Each returns a `VarnaChatInviteLink`:

```python
link = await bot.create_chat_invite_link(
    -100123,
    name='Temporary',
    member_limit=100,
    creates_join_request=True,
)
print(link.invite_link, link.name, link.creator.full_name)

edited = await bot.edit_chat_invite_link(
    -100123,
    link.invite_link,
    name='VIP',
    member_limit=50,
)
print(edited.name, edited.member_limit)

revoked = await bot.revoke_chat_invite_link(-100123, link.invite_link)
print(revoked.is_revoked)  # True
```

`VarnaChatInviteLink` exposes `invite_link`, `creator`, `name`,
`expire_date`, `member_limit`, `creates_join_request`, `is_primary`,
`is_revoked`, `pending_join_request_count`, `subscription_period`,
`subscription_price` and `description`.

`VarnaChatMember` models the `ChatMember` union. It exposes the shared
`status` and `user` fields plus every field of the individual member types
(`creator`, `administrator`, `member`, `restricted`, `left`, `kicked`).
Boolean flags from other member types default to `False`, and the
`is_creator`, `is_administrator`, `is_regular_member`, `is_restricted`,
`is_left` and `is_kicked` properties let you branch on the member status.

### Ephemeral messages

Ephemeral interactions let a bot and a single group/supergroup member talk
privately on the public timeline. The exchange is invisible to everyone else
and may disappear automatically.

Mark a command as ephemeral with `is_ephemeral=True` so the command a user
sends stays visible only to that user and the bot:

```python
commands = [
    VarnaBotCommand('secret', 'Talk to me privately', is_ephemeral=True),
]
await client.set_my_commands(commands)
```

Send an ephemeral reply back to a user with `receiver_user_id` (or
`callback_query_id` from a callback query):

```python
await client.send_message(
    chat_id=-100123,
    text='This is only for you',
    receiver_user_id=42,
)
```

Incoming ephemeral messages expose `ephemeral_message_id` and the
`is_ephemeral` property. Reply to one with `message.reply_ephemeral()`:

```python
if message.is_ephemeral:
    await message.reply_ephemeral('I can see your message')
```

Messages the bot sends also carry `receiver_user` (the user who received
it) and `is_from_offline`. Use the model helpers to edit or delete them:

```python
await message.edit_ephemeral_text('updated text')
await message.edit_ephemeral_caption('new caption')
await message.edit_ephemeral_reply_markup()
await message.delete_ephemeral()
```

The client exposes the matching low-level methods:
`edit_ephemeral_message_text`, `edit_ephemeral_message_media`,
`edit_ephemeral_message_caption`, `edit_ephemeral_message_reply_markup` and
`delete_ephemeral_message`.

### Reactions

Set or change reactions on a message with `set_message_reaction`. The
`reaction` parameter is a list of reaction type payloads:

```python
await bot.set_message_reaction(
    chat_id,
    message_id,
    reaction=[{'type': 'emoji', 'emoji': '❤'}],
    is_big=True,
)
```

`{'type': 'custom_emoji', 'custom_emoji_id': '...'}` selects a custom emoji.
Pass an empty list to remove all reactions. From a `VarnaMessage` object the
same action is available as `await message.set_reaction(reaction, is_big=...)`.

Reactions can also be built with the specialized `ReactionType` helpers:

```python
from varna import custom_emoji_reaction, emoji_reaction, paid_reaction

await message.set_reaction([emoji_reaction('❤')])
await message.set_reaction([custom_emoji_reaction('emoji-id')])
await message.set_reaction([paid_reaction()])
```

The matching classes are `VarnaReactionTypeEmoji`, `VarnaReactionTypeCustomEmoji`
and `VarnaReactionTypePaid`, all extending `VarnaReactionType`. Use
`VarnaReactionType.from_dict(data)` to parse a raw `ReactionType` payload
(for example the items of `VarnaChatFullInfo.available_reactions`).

## Models

Every model wraps the raw JSON dictionary returned by the API and exposes its
fields as attributes.

- `VarnaUpdate`
- `VarnaMessage`
- `VarnaMessageEntity`
- `VarnaMessageEntities`
- `VarnaChat`
- `VarnaChatFullInfo`
- `VarnaChatInviteLink`
- `VarnaChatMember`
- `VarnaChatPhoto`
- `VarnaUser`
- `VarnaBotFullInfo`
- `VarnaCallbackQuery`
- `VarnaInlineQuery`
- `VarnaChosenInlineResult`
- `VarnaChatJoinRequest`
- `VarnaChatAction`
- `VarnaPhotoSize`
- `VarnaFile`
- `VarnaDocument`
- `VarnaAudio`
- `VarnaAnimation`
- `VarnaVideo`
- `VarnaVoice`
- `VarnaSticker`
- `VarnaReactionType`
- `VarnaReactionTypeEmoji`
- `VarnaReactionTypeCustomEmoji`
- `VarnaReactionTypePaid`
- `InputMedia`
- `InputMediaPhoto`
- `InputMediaVideo`
- `InputMediaAudio`
- `InputMediaDocument`
- `InputMediaLivePhoto`
- `VarnaBotCommand`
- `VarnaBotCommandScope`

Models such as `VarnaMessage`, `VarnaCallbackQuery` and `VarnaInlineQuery`
also expose outbound helpers (`.reply`, `.answer`, etc.) when a client is
attached.

### Replies

When a message is a reply to another message, the original message is
exposed as a fully-formed `VarnaMessage` through `message.replied_message`:

```python
if message.replied_message is not None:
    print(message.replied_message.text)
    print(message.replied_message.from_user)
```

The attribute is `None` for messages that are not replies. The replied-to
message also receives the attached bot, so its helpers remain usable.

### Photos

A photo message exposes its available sizes as `VarnaPhotoSize` objects
(`message.photo`) and the largest one through `message.largest_photo`.

```python
if message.is_photo:
    for size in message.photo:
        print(size.width, size.height, size.file_size)

    largest = message.largest_photo
    contents = await largest.download()
```

`VarnaPhotoSize` exposes `file_id`, `file_unique_id`, `width`, `height` and
`file_size`, plus `get_file()` and `download()` helpers. `VarnaFile` (the
result of `getFile`) exposes `file_id`, `file_unique_id`, `file_size`,
`file_path`, and `download()`.

`VarnaMessage` also provides `send_photo()` and `reply_photo()` when a client
is attached.

### Documents

Document messages expose `message.document` as a `VarnaDocument` and
`message.is_document` as a boolean.

```python
if message.is_document:
    print(message.document.file_name)
    print(message.document.mime_type)
    contents = await message.download_document()
```

`VarnaDocument` exposes `file_id`, `file_unique_id`, `thumbnail`,
`file_name`, `mime_type` and `file_size`, plus `get_file()` and
`download()`. `VarnaMessage` also provides `send_document()`,
`reply_document()` and `download_document()` when a bot is attached.

### Audio

Audio messages expose `message.audio` as a `VarnaAudio` and
`message.is_audio` as a boolean.

```python
if message.is_audio:
    print(message.audio.title, message.audio.performer, message.audio.duration)
    contents = await message.download_audio()
```

`VarnaAudio` exposes `file_id`, `file_unique_id`, `duration`, `performer`,
`title`, `file_name`, `mime_type`, `file_size` and `thumbnail`, plus
`get_file()` and `download()`. `VarnaMessage` also provides `send_audio()`,
`reply_audio()` and `download_audio()` when a bot is attached.

### Videos

Video messages expose `message.video` as a `VarnaVideo` and
`message.is_video` as a boolean.

```python
if message.is_video:
    print(message.video.width, message.video.height, message.video.duration)
    contents = await message.download_video()
```

`VarnaVideo` exposes `file_id`, `file_unique_id`, `width`, `height`,
`duration`, `thumbnail`, `cover`, `start_timestamp`, `file_name`,
`mime_type` and `file_size`, plus `get_file()` and `download()`.
`VarnaMessage` also provides `send_video()`, `reply_video()` and
`download_video()` when a bot is attached.

### Animations (GIFs)

Animation messages expose `message.animation` as a `VarnaAnimation` and
`message.is_animation` as a boolean.

```python
if message.is_animation:
    print(
        message.animation.width,
        message.animation.height,
        message.animation.duration,
    )
    contents = await message.download_animation()
```

`VarnaAnimation` exposes `file_id`, `file_unique_id`, `width`, `height`,
`duration`, `thumbnail`, `file_name`, `mime_type` and `file_size`, plus
`get_file()` and `download()`. `VarnaMessage` also provides
`send_animation()`, `reply_animation()` and `download_animation()` when a
bot is attached.

### Voice notes

Voice messages expose `message.voice` as a `VarnaVoice` and
`message.is_voice` as a boolean.

```python
if message.is_voice:
    print(message.voice.duration)
    contents = await message.download_voice()
```

`VarnaVoice` exposes `file_id`, `file_unique_id`, `duration`, `mime_type`
and `file_size`, plus `get_file()` and `download()`. `VarnaMessage` also
provides `send_voice()`, `reply_voice()` and `download_voice()` when a
bot is attached.

### Stickers

Sticker messages expose `message.sticker` as a `VarnaSticker` and
`message.is_sticker` as a boolean.

```python
if message.is_sticker:
    print(message.sticker.emoji, message.sticker.type)
    contents = await message.download_sticker()
```

`VarnaSticker` exposes `file_id`, `file_unique_id`, `type`, `width`,
`height`, `is_animated`, `is_video`, `thumbnail`, `emoji`, `set_name`,
`premium_animation`, `mask_position`, `custom_emoji_id`,
`needs_repainting` and `file_size`, plus `get_file()` and `download()`.
The `mask_position` attribute is a `VarnaMaskPosition` with `point`,
`x_shift`, `y_shift` and `scale` attributes.
`VarnaMessage` also provides `send_sticker()`, `reply_sticker()` and
`download_sticker()` when a bot is attached.

Sticker sets are available through `bot.get_sticker_set(name)`, which
returns a `VarnaStickerSet` with `name`, `title`, `sticker_type`,
`stickers` (a list of `VarnaSticker`) and an optional `thumbnail`. To
build or modify sticker sets, use `VarnaInputSticker` and the sticker set
helpers on `VarnaBot` (`create_new_sticker_set`, `add_sticker_to_set`,
`replace_sticker_in_set`, `set_sticker_position_in_set`,
`set_sticker_emoji_list`, `set_sticker_keywords`,
`set_sticker_mask_position`, `set_sticker_set_title`,
`set_sticker_set_thumbnail`, `set_custom_emoji_sticker_set_thumbnail` and
`delete_sticker_set`). `upload_sticker_file` uploads a local file before
referencing it in a `VarnaInputSticker`.

### Media groups

Send an album of 2-10 media with `send_media_group`, describing each item
with an `InputMedia` object:

```python
from varna import InputMediaPhoto, InputMediaVideo

await bot.send_media_group(
    chat,
    [
        InputMediaPhoto('photo-file-id', caption='before'),
        InputMediaVideo('video-file-id', caption='after'),
    ],
)
```

The supported types are `InputMediaPhoto`, `InputMediaVideo`,
`InputMediaAudio`, `InputMediaDocument` and `InputMediaLivePhoto`, all
extending `InputMedia`. The `media` argument of each accepts a `file_id`,
an HTTP URL, or an `InputFile` for local uploads; `InputMediaVideo` also
accepts `thumbnail` and `cover`, and `InputMediaLivePhoto` requires a
`photo` (its static image). From a `VarnaMessage` object the same action is
available as `await message.send_media_group(media)` and
`await message.reply_media_group(media)`.

### Message entities

`VarnaMessage.entities` holds the raw entity dictionaries, while
`VarnaMessage.message_entities` exposes them processed as a
`VarnaMessageEntities` collection of `VarnaMessageEntity` objects.

```python
for entity in message.message_entities:
    print(entity.type, entity.text)

message.message_entities.urls  # ['https://...']
message.message_entities.mentions  # ['ada']
message.message_entities.hashtags  # ['hola']
message.message_entities.commands  # [VarnaCommand(...)]
message.message_entities.of_type('bold')  # list of bold entities
```

### Users and chat membership

When a `VarnaUser` is produced with an attached bot (for example
`message.from_user`, `callback_query.from_user` or
`inline_query.from_user`), it can look up its own status in a chat:

```python
member = await message.from_user.get_chat_member(chat_id)
print(member.status, member.is_administrator)

if await message.from_user.is_admin(chat_id):
    await message.reply('Welcome back, admin!')
```

`get_chat_member(chat_id)` returns a `VarnaChatMember`. The convenience
helpers `is_creator`, `is_admin`/`is_administrator`, `is_member`,
`is_restricted`, `is_left` and `is_banned` answer directly with a boolean.

```python
is_owner = await message.from_user.is_creator(chat_id)
is_admin = await message.from_user.is_admin(chat_id)
is_member = await message.from_user.is_member(chat_id)
is_banned = await message.from_user.is_banned(chat_id)
```

### Keyboard helpers

Varna bundles helpers for both inline and reply keyboards. They serialize
themselves to the JSON payloads accepted by the Bot API via `.to_dict()`, so
they can be passed as the `reply_markup` argument of any send method.

Inline keyboards use `InlineKeyboardButton`, `InlineKeyboardMarkup`, and the
`button`/`keyboard` builder helpers.

Reply keyboards use `KeyboardButton` and `ReplyKeyboardMarkup`:

```python
from varna import KeyboardButton, ReplyKeyboardMarkup

markup = ReplyKeyboardMarkup(
    [
        [KeyboardButton('Yes'), KeyboardButton('No')],
        [KeyboardButton('Cancel')],
    ],
    resize_keyboard=True,
    one_time_keyboard=True,
)

await message.reply('Choose an option', reply_markup=markup)
```

`ReplyKeyboardRemove` removes the current reply keyboard, and `ForceReply`
forces a reply from the user:

```python
from varna import ForceReply, ReplyKeyboardRemove

await message.reply('Done', reply_markup=ReplyKeyboardRemove())
await message.reply('What is your name?', reply_markup=ForceReply())
```
