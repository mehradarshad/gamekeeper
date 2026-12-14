"""GameKeeper 4 · Telegram game host."""
import asyncio
import logging
import os
import re
from contextlib import suppress
from telegram.error import TelegramError
from telegram import BotCommand, BotCommandScopeAllGroupChats, MenuButtonWebApp, WebAppInfo
from telegram.ext import ApplicationBuilder, MessageHandler, CallbackQueryHandler, filters
from app import database
from app.core.config import TOKEN, env
from app.handlers.router import route
from app.services.delivery import ticker
from app.services import mini_server

class SafeLog(logging.Formatter):

    def format(self, record):
        value = super().format(record)
        if TOKEN:
            value = value.replace(TOKEN, '[redacted]')
        return re.sub('[0-9]{6,}:[\\w-]{25,}', '[redacted]', value)

def logging_setup():
    handler = logging.StreamHandler()
    handler.setFormatter(SafeLog('%(asctime)s %(levelname)s %(name)s %(message)s'))
    logging.basicConfig(handlers=[handler], level=env.get('LOG_LEVEL', 'INFO').upper(), force=True)
    for name in ('httpx', 'httpcore', 'telegram'):
        logging.getLogger(name).setLevel(logging.WARNING)

async def ready(app):
    await mini_server.start(app)
    commands = {'play': 'بازی جدید · Play', 'join': 'ورود با کد · Join by code',
                'rooms': 'روم‌ها · Resume', 'rank': 'جدول گروه · Group ranking',
                'help': 'راهنما · Help', 'guess': 'حدس · Guess', 'number': 'عدد · Number',
                'leave': 'خروج · Leave', 'end': 'پایان · End', 'language': 'زبان گروه · Language'}
    try:
        await app.bot.set_my_commands([BotCommand('start', 'ورود به بازی · Play')])
        await app.bot.set_my_commands([BotCommand(k, v) for k, v in commands.items()],
                                      scope=BotCommandScopeAllGroupChats())
    except TelegramError:
        logging.warning("Could not update the Telegram command menu.")
    try:
        web = WebAppInfo(url=app.bot_data['mini_url'] + '?play=1')
        await app.bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text='GameKeeper', web_app=web))
    except TelegramError:
        logging.warning("Menu button unavailable. Open with /start.")
    app.bot_data['clock'] = asyncio.create_task(ticker(app.bot))

async def stop(app):
    await mini_server.stop(app)
    task = app.bot_data.pop('clock', None)
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task

async def error(update, context):
    logging.error('Update failed: %s', type(context.error).__name__)

def build():
    if not TOKEN:
        raise SystemExit('Set BOT_TOKEN in .env or your environment.')
    app = ApplicationBuilder().token(TOKEN).post_init(ready).post_stop(stop).concurrent_updates(False).build()
    app.add_handler(CallbackQueryHandler(route))
    app.add_handler(MessageHandler(filters.UpdateType.MESSAGE & (filters.TEXT | filters.StatusUpdate.NEW_CHAT_MEMBERS), route))
    app.add_error_handler(error)
    return app

def main():
    os.umask(0o077)
    logging_setup()
    app = build()
    database.init()
    try:
        app.run_polling(drop_pending_updates=False, allowed_updates=['message', 'callback_query'])
    except TelegramError as exc:
        raise SystemExit(f'Telegram connection failed ({type(exc).__name__}). Check the token and network.') from None
if __name__ == '__main__':
    main()
