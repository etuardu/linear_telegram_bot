# Linear Telegram Bot

A minimal single-file library for building Telegram bots in Python using a **linear, generator-based** flow. Instead of managing state machines or conversation handlers, write conversational logic as simple sequential code.

## How It Works

Commands are routed to Python generator functions. Each `yield` sends a message to the user and pauses until the next user input, which is retrieved via `chat.read()`. This makes multi-step conversations read like straight-line code.

## Quick Start

```bash
pip install -r requirements.txt
cp .env.example .env  # add your bot token
python app.py # launch the demo bot
```

## Usage

```python
import linear_telegram_bot as bot

@bot.route('greet')
def cmd_greet(chat):
    yield "What's your name?"
    name = chat.read()
    yield f"Nice to meet you, {name}!"

@bot.route(None)  # default route for unmatched input
def cmd_default(chat):
    yield "Unknown command. Try /greet"

bot.run("YOUR_BOT_TOKEN")
```

## API

| Decorator / Method | Description |
|---|---|
| `@bot.route('command')` | Register a handler for `/command` |
| `@bot.route(None)` | Default handler for unmatched messages |
| `chat.read()` | Wait for and return the next user message |
| `chat.set_data(key, value)` | Store per-chat data |
| `chat.get_data(key, default)` | Retrieve per-chat data |
| `chat.abort()` | Abort the current conversation flow |
| `chat.update` | Access the raw `telegram.Update` object |
| `bot.keyboard(matrix)` | Build a reply keyboard from a 2D list |
| `bot.run(token)` | Start the bot (polling) |

## Examples

> **Tip:** `app.py` is a fully working demo bot. Read it for a reference implementation and customize it to your needs.

### Named command and default route

```python
@bot.route('start')
def cmd_start(chat):
    yield "Hello! Use /help for options."

@bot.route(None)
def cmd_default(chat):
    yield "Unknown command."
```

### Multi-step conversation with `chat.read()`

```python
@bot.route('order')
def cmd_order(chat):
    yield "What would you like to order?"
    item = chat.read()
    yield "How many?"
    qty = chat.read()
    yield f"Got it: {qty}x {item}."
```

### Storing and retrieving per-chat data

```python
@bot.route('register')
def cmd_register(chat):
    yield "Pick a username:"
    username = chat.read()
    chat.set_data("username", username)

@bot.route('whoami')
def cmd_whoami(chat):
    name = chat.get_data("username", "anonymous")
    yield f"You are **{name}**."
```

### Aborting a flow

```python
@bot.route('cancel')
def cmd_cancel(chat):
    chat.abort()
    yield "Operation cancelled.", None

@bot.route('long_task')
def cmd_long_task(chat):
    yield "Step 1 done. Continue?"
    if chat.read() == "no":
        return  # generator ends, flow resets
    yield "Step 2 done."
```

### Accessing the raw update

```python
@bot.route('info')
def cmd_info(chat):
    user = chat.update.effective_user
    yield f"Hi @{user.username} (id: {user.id})!"
```

### Reply keyboard

```python
@bot.route('menu')
def cmd_menu(chat):
    yield "Choose an option:", [["Pizza", "Pasta"], ["/cancel"]]
    choice = chat.read()
    yield f"You picked: {choice}", None
```

### Removing a keyboard

```python
@bot.route('done')
def cmd_done(chat):
    yield "All done!", None  # or yield "Done.", bot.keyboard(None)
```

## Yield Values

Generators can yield:
- **String** — sent as a plain text message (Markdown parsed)
- **Tuple `(text, keyboard_matrix)`** — message with a reply keyboard
- **`None` as keyboard** — no keyboard (or use `bot.keyboard(None)` to remove)

## Project Structure

```
linear_telegram_bot.py  # library (153 lines)
app.py                  # demo bot
requirements.txt        # python-telegram-bot==21.6
.env.example            # token template
```
