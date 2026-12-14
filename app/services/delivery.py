"""One editable card per audience. Public cards never contain private role markup."""
import asyncio
import time
import hashlib
import logging
from telegram.error import BadRequest, TelegramError
from app import database as db
from app.keyboards import controls
from app.services.engine import expired
log = logging.getLogger('gamekeeper')
lock = asyncio.Lock()
cache = {}

async def show(bot, key, chat, content, new=False):
    old = db.card(key, chat)
    if not content and (not old):
        return True
    text, markup = content or ('🔒 · پایان مرحله / Phase closed', None)
    fingerprint = hashlib.sha256((text + (markup.to_json() if markup else '')).encode()).digest()
    cache_key = (key, chat, old)
    if not new and old and (cache.get(cache_key) == fingerprint):
        return True
    if len(cache) > 3000:
        cache.clear()
    try:
        if old and (not new):
            try:
                await bot.edit_message_text(chat_id=chat, message_id=old, text=text, reply_markup=markup)
                cache[cache_key] = fingerprint
                return True
            except BadRequest as exc:
                if 'not modified' in str(exc).lower():
                    cache[cache_key] = fingerprint
                    return True
                if 'not found' not in str(exc).lower() and "can't be edited" not in str(exc).lower():
                    raise
        sent = await bot.send_message(chat_id=chat, text=text, reply_markup=markup)
        db.card(key, chat, sent.message_id)
        cache[key, chat, sent.message_id] = fingerprint
        return True
    except TelegramError as exc:
        log.warning('Delivery unavailable (%s)', type(exc).__name__)
        return False

async def publish(bot, r, new=False):
    if not r.chat:
        return False
    users = list(r.ids)
    personal = [controls(r, i, secret=True) for i in users]
    ok = await asyncio.gather(*(show(bot, r.key + ':dm', int(i), p) for i, p in zip(users, personal)))
    failed = [i for i, p, success in zip(users, personal, ok) if p and (not success)]
    if failed and r.active:
        r.reset(r.tr('پی‌وی را باز و /start کنید؛ سپس دوباره شروع کنید. ', 'Open the bot and /start, then restart. ') + r.names(failed))
        db.save(r)
        await asyncio.gather(*(show(bot, r.key + ':dm', int(i), None) for i in users))
    card = controls(r, username=bot.username)
    delivered = await show(bot, r.key, r.chat, card, new)
    if r.active and not delivered:
        r.reset(r.tr('ارتباط قطع شد. با /rooms برگردید.', 'Delivery failed. Use /rooms.'))
        db.save(r)
        await publish(bot, r)
    return delivered and not failed

async def remind(bot, r):
    """Private nudges never list pending roles in the shared room."""
    now = int(time.time())
    s = r.state
    r.check(now - s.get('_reminded', 0) >= 60, 'هر دقیقه یک یادآوری مجاز است.', 'Wait one minute.')
    recipients = r.ids
    if r.kind == 'mafia':
        from app.games.mafia import actors
        recipients = actors(s) if r.phase == 'night' else [r.host] if r.phase == 'day' else s['alive']
    elif r.kind == 'fake' and r.phase == 'guess':
        recipients = [s['fake']]
    elif r.kind == 'truths':
        recipients = [s['actor']] if r.phase == 'play' else [i for i in r.ids if i != s['actor']]
    elif r.kind == 'names' and r.phase == 'review':
        recipients = [r.host]
    elif r.kind == 'spy' and r.phase == 'play':
        recipients = [s['order'][s['index']]]
    elif 'turn' in s and r.phase == 'play':
        recipients = [s['turn']]
    elif r.kind in ('charades', 'who', 'taboo'):
        recipients = [s['actor']]
    if r.phase not in ('review', 'day') and (not (r.kind == 'spy' and r.phase == 'play')):
        recipients = [i for i in recipients if i not in s.get('box', {})]
    s['_reminded'] = now
    db.save(r)

    async def nudge(i):
        try:
            await bot.send_message(chat_id=int(i), text='🔔 ' + r.key + r.tr(' · دوستانت در گروه منتظرند.', ' · Your group is waiting in the group chat.'))
        except TelegramError:
            log.warning('Reminder unavailable')
    await asyncio.gather(*(nudge(i) for i in recipients))

async def sweep(bot):
    now = int(time.time())
    from app.services.mini import expire_reveals
    expire_reveals(now)
    for r in db.rooms():
        if expired(r, now):
            db.save(r)
            if r.chat:
                await publish(bot, r)
    if now // 300 != getattr(sweep, 'slot', -1):
        db.cleanup(now)
        sweep.slot = now // 300

async def ticker(bot):
    while True:
        try:
            async with lock:
                await sweep(bot)
        except Exception as exc:
            log.error('Room maintenance failed (%s)', type(exc).__name__)
        await asyncio.sleep(5)
