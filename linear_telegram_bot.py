#!/usr/bin/env python
from functools import wraps
import asyncio
import contextlib
import logging
from typing import NoReturn, OrderedDict
from telegram import Bot, Update
from telegram.error import Forbidden, NetworkError
from telegram import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

CHAT_DATA = dict()
COMMANDS = OrderedDict()
DEFAULT_COMMAND = None

class Chat:
    def __init__(self, update):
        global CHAT_DATA
        self._chat_data = CHAT_DATA[update.message.chat_id]
        self.update = update
        if not self._chat_data.get('app'):
            self._chat_data['app'] = dict()
    def read(self):
        return self._chat_data['last_msg']
    def abort(self):
        self._chat_data['gen'] = None
    def set_data(self, key, value):
        self._chat_data['app'][key] = value
    def get_data(self, key, default=None):
        return self._chat_data['app'].get(key, default)
    def clear_data(self):
        self._chat_data['app'] = None

def keyboard(matrix):
    if not matrix:
        return ReplyKeyboardRemove()
    keys = [
        [
            KeyboardButton(cell) for cell in row
        ] for row in matrix
    ]
    return ReplyKeyboardMarkup(keys, resize_keyboard=True)

def route(argument):
    def decorator(function):
        global COMMANDS
        global DEFAULT_COMMAND
        if not argument:
            DEFAULT_COMMAND = function
        else:
            COMMANDS[argument] = function
        @wraps(function)
        def wrapper(*args, **kwargs):
            retval = function(*args, **kwargs)
            return retval
        return wrapper
    return decorator

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
# set higher logging level for httpx to avoid all GET and POST requests being logged
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

async def main(handle_messages, token) -> NoReturn:
    """Run the bot."""
    # Here we use the `async with` syntax to properly initialize and shutdown resources.
    async with Bot(token) as bot:
        # get the first pending update_id, this is so we can skip over it in case
        # we get a "Forbidden" exception.
        try:
            update_id = (await bot.get_updates())[0].update_id
        except IndexError:
            update_id = None

        logger.info("listening for new messages...")
        while True:
            try:
                update_id = await handle_text_updates(bot, update_id, handle_messages)
            except NetworkError as e:
                logger.error(f"NetworkError: {e.message}")
                await asyncio.sleep(1)
            except Forbidden:
                # The user has removed or blocked the bot.
                update_id += 1


async def handle_text_updates(bot: Bot, update_id: int, handle_messages) -> int:
    # Request updates after the last update_id
    updates = await bot.get_updates(offset=update_id, timeout=10, allowed_updates=Update.ALL_TYPES)
    for update in updates:
        next_update_id = update.update_id + 1
        # your bot can receive updates without messages
        # and not all messages contain text
        if update.message and update.message.text:
            chat_id = update.message.chat_id
            if not chat_id in CHAT_DATA:
                CHAT_DATA[chat_id] = dict()
            logger.info("Found message %s!", update.message.text)
            await handle_messages(update, CHAT_DATA[chat_id])
        return next_update_id
    return update_id

def run(token):
    with contextlib.suppress(KeyboardInterrupt):  # Ignore exception when Ctrl-C is pressed
        asyncio.run(main(handle_messages, token))

async def handle_messages(update, chat_data):
    text = update.message.text

    for cmd, fun in COMMANDS.items():
        if text == f'/{cmd}':
            chat_data['gen'] = fun(Chat(update))
            return await cmd_handler(update, chat_data, first_iteration=True)
        if chat_data.get('gen'):
            return await cmd_handler(update, chat_data)

    chat_data['gen'] = DEFAULT_COMMAND(Chat(update))
    return await cmd_handler(update, chat_data)

async def cmd_handler(update, chat_data, first_iteration=False):
    text = update.message.text
    chat_data['last_msg'] = text
    reply = None
    try:
        reply = next(chat_data['gen'])
        logger.info('reply:', reply)
    except StopIteration:
        print("StopIteration")
        chat_data['gen'] = None
        if first_iteration:
            # the command immediately aborted: do nothing
            logger.info("do nothing. chat_data:", chat_data)
            return 

        return await handle_messages(update, chat_data)
        # the generator was exausted, reprocess the update

    if hasattr(reply, 'lower'):
        # is a string-like object
        return await update.message.reply_text(reply, parse_mode="Markdown")

    if len(reply) != 2:
        raise TypeError(
            f'Route generators must yield a string e.g. "reply", or a tuple e.g. ["reply", keyboard]. Yielded: {reply} from {chat_data["gen"]}'
        )

    return await update.message.reply_text(
        reply[0],
        reply_markup=keyboard(reply[1]),
        parse_mode="Markdown"
    )
