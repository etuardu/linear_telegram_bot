#!/usr/bin/env python3
import os
from dotenv import load_dotenv
import linear_telegram_bot as bot

load_dotenv()
TOKEN=os.getenv('TELEGRAM_BOT_SECRET_TOKEN')

@bot.route('abort')
def cmd_abort(chat):
    chat.abort()
    yield "The current operation was aborted.", None

@bot.route(None) # default route
def cmd_default(chat):
    yield f"I don't understand. Try a command like /hello."

@bot.route('hello')
def cmd_hello(chat):
    yield "What's your name?"
    name = chat.read()
    yield f"Hello {name}! Where are you from?"
    place = chat.read()
    chat.set_data("name", name)
    chat.set_data("place", place)
    yield f"Ok, good. Try /memo to test my memory"

@bot.route('memo')
def cmd_memo(chat):
    username = chat.update.effective_user.username
    options = ['name', 'place']
    yield f"Your username is @{username}. What else do you want to know about you?", [options + ['/abort']]
    which_info = chat.read()
    if not which_info in options:
        yield "I don't know what you're talking about.", None
        return
    yield f"Your {which_info} is {chat.get_data(which_info)}", None

if __name__ == "__main__":
    bot.run(TOKEN)
