"""Telegram transport. Unsolicited private text is never a secret."""
import random
import re
from telegram.error import TelegramError
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo, ReplyKeyboardRemove
from app import database as db
from app.core.room import Rule, clean, digits
from app.games.catalog import GAMES, guide, title, options
from app.keyboards import setup, kb, controls, room_key, panel
from app.services import engine
from app.services.delivery import lock, publish, show

async def member(bot, chat, u):
    try:
        m = await bot.get_chat_member(chat, int(u))
        return m.status in ('creator', 'administrator', 'member') or (m.status == 'restricted' and m.is_member)
    except TelegramError:
        return False

def split_command(text):
    cmd, _, args = text.partition(' ')
    return (cmd.split('@')[0].lstrip('/').lower(), args.strip())

async def route(update, ctx):
    if not update.effective_user or not update.effective_message or (not update.effective_chat):
        return
    q = update.callback_query
    if q:
        try:
            await q.answer()
        except TelegramError:
            pass
    async with lock:
        try:
            await dispatch(update, ctx)
        except Rule as exc:
            await update.effective_message.reply_text(str(exc))

async def dispatch(update, ctx):
    msg = update.effective_message
    uid = str(update.effective_user.id)
    chat = update.effective_chat.id
    group = chat if chat < 0 else 0
    q = update.callback_query
    bot = ctx.bot
    name, pref = db.profile(uid)
    lang = db.group(chat) if group else pref or 'fa'

    def tr(f, e):
        return e if lang == 'en' else f

    async def say(text, markup=None):
        await msg.reply_text(text, reply_markup=markup)

    async def edit(text, markup=None):
        if q and (q.data or '').split('|')[0] in ('m', 'n', 'pick', 'help', 'guide', 'rank'):
            try:
                await q.edit_message_text(text=text, reply_markup=markup)
                return
            except TelegramError:
                pass
        await say(text, markup)

    async def launch(key=''):
        url = getattr(ctx, 'bot_data', {}).get('mini_url')
        if not url:
            return await say(tr('اتصال بازی برقرار نیست. کمی بعد دوباره امتحان کن.', 'GameKeeper is offline. Please try later.'))
        url += '?play=1&lang=' + lang
        if key and re.fullmatch('[A-Z0-9]{6}', key):
            url += '&room=' + key
        button = InlineKeyboardButton(tr('🎮 ورود به بازی', '🎮 Play now'), web_app=WebAppInfo(url=url))
        # Remove the old persistent reply keyboard once for returning players.
        if pref and not ctx.user_data.get('keyboard_removed'):
            await say('GameKeeper', ReplyKeyboardRemove())
            ctx.user_data['keyboard_removed'] = True
        await say(tr('بازی، روم‌ها و پروفایل', 'Games, rooms and profile'), InlineKeyboardMarkup([[button]]))

    def player_name():
        if name:
            return name
        label = clean(getattr(update.effective_user, 'first_name', '') or '') or tr('بازیکن', 'Player')
        db.register(uid, label, pref or lang)
        return label

    async def join(r):
        if uid not in r.players:
            engine.join(r, uid, player_name())
            db.save(r)
        await publish(bot, r)

    async def create(k, n, m):
        r = engine.create(k, n, m, uid, player_name(), lang, group)
        db.save(r)
        await publish(bot, r)

    async def rooms():
        rows = []
        for r in db.rooms():
            if group == r.chat and uid in r.players and r.phase != 'closed':
                label = title(r.kind, lang) + ' · ' + r.key + ' · ' + r.players[r.host]
                rows.append([(label, room_key(r, 'resume'))])
        await say(tr('روم‌ها', 'Rooms') if rows else tr('رومی نداری.', 'No rooms.'), kb(rows[:50]))

    async def ranking(days):
        result = db.ranking(group, days)
        title_text = tr('رتبه‌بندی گروه', 'Group ranks')
        text = title_text + f' · {days} ' + tr('روز', 'days') + '\n'
        text += '\n'.join((f'{i}. {label}  ⭐ {points}  🎮 {games}' for i, (label, points, games) in enumerate(result, 1))) or tr('هنوز نتیجه‌ای ثبت نشده.', 'No games yet.')
        await edit(text, kb([[(tr('هفتگی', 'Week'), 'rank|7'), (tr('ماهانه', 'Month'), 'rank|30')]]))

    async def help_list():
        await edit(tr('راهنما · روی بازی بزن. برای بازگشت به بازی /rooms و برای پایان /end را بزن.', 'Guide · Choose a game. /rooms to resume, /end to close.'), kb([[(title(k, lang), 'guide|' + k)] for k in GAMES]))

    async def confirm(r, op, arg):
        text = {'leave': tr('خروج؟', 'Leave?'), 'kick': tr('حذف ', 'Remove ') + r.players.get(arg, ''), 'close': tr('بستن روم؟', 'Close room?'), 'back': tr('بازگشت به لابی؟', 'Return to lobby?')}[op]
        if op == 'leave':
            arg = uid
        if r.active:
            text += '\n' + tr('دست فعلی بدون امتیاز پایان می‌یابد.', 'This round will end unscored.')
        await say(text, kb([[('✅', room_key(r, op, arg)), ('✖️', 'dismiss|' + uid)]]))
    raw = (msg.text or '').strip() if not q else ''
    if raw.startswith('/') and '@' in raw.split()[0] and (raw.split()[0].split('@')[-1].lower() != bot.username.lower()):
        return
    cmd, args = split_command(raw) if raw.startswith('/') else ('', '')
    buttons = (q.data or '').split('|') if q else []
    if getattr(msg, 'new_chat_members', None):
        if any((m.id == bot.id for m in msg.new_chat_members)):
            db.group(group, pref or 'fa')
            await say('🎲 GameKeeper · /play')
        return
    if raw.casefold() in ('پایان بازی', 'اتمام بازی', 'لغو بازی', 'end game', 'stop game'):
        cmd = 'end'
    if group and (not q) and (not cmd) and (not digits(raw).isdecimal()) and (not getattr(msg, 'reply_to_message', None)):
        return
    if not group:
        if cmd == 'start':
            if args == 'setup':
                return await say(tr('پیام‌های خصوصی بازی فعال شد. به گروه برگرد.', 'Private game messages enabled. Return to the group.'))
            if re.fullmatch('room_[A-Za-z0-9]{6}', args):
                key = args[5:].upper()
                r = db.load(key)
                if r and r.chat:
                    r.check(await member(bot, r.chat, uid), 'از دکمهٔ ورود داخل گروه استفاده کن.', 'Join using the group button.')
                    await join(r)
                    return await say(tr('عضویت ثبت شد. به گروه برگرد.', 'Joined. Return to the group.'))
                return await launch(key)
            return await launch()
        # Private chats accept only secret actions for existing group games.
        if q:
            if len(buttons) != 5 or buttons[0] != 'r' or buttons[3] != 'dm':
                return
        elif cmd not in ('answer', 'secret'):
            return
    if group and cmd in ('rules', 'help'):
        return await help_list()
    if group and cmd in ('rank', 'ranking'):
        return await ranking(7)
    if buttons:
        op, *p = buttons
        lengths = {'m': (1, 2), 'n': (3,), 'pick': (4,), 'create': (4,), 'guide': (1,), 'rank': (1,), 'r': (4,)}
        if op in lengths and len(p) not in lengths[op]:
            raise Rule('⏳ /rooms')
        if op in ('m', 'n', 'pick') and (p[0] not in ('all', 'party', 'quick') or (len(p) > 1 and p[1] not in ('live', 'online'))):
            raise Rule('⏳ /play')
        if op in ('n', 'pick', 'create') and p[2] not in {str(n) for n in range(1, 21)}:
            raise Rule('⏳ /play')
        if op == 'create' and p[1] not in GAMES:
            raise Rule('⏳ /play')
        if op == 'dismiss':
            if p == [uid]:
                await q.edit_message_reply_markup(reply_markup=None)
            return
        if op == 'rank' and p[0] in ('7', '30'):
            return await ranking(int(p[0]))
        if op == 'guide' and p[0] in GAMES:
            k = p[0]
            return await edit(title(k, lang) + f' · {GAMES[k].low}–{GAMES[k].high}\n🤝 ' + guide(k, lang, 'live') + '\n🌐 ' + guide(k, lang, 'online'), kb([[('↩', 'help')]]))
        if op == 'help':
            return await help_list()
        if op == 'm':
            return await edit(*setup(lang, *p))
        if op == 'n':
            return await edit(*setup(lang, p[0], p[1], int(p[2])))
        if op == 'pick':
            cat, m, n, k = p
            choices = options(int(n), cat)
            if not choices:
                raise Rule('⏳ /play')
            if k == 'random':
                k = random.choice(choices)
            if k not in choices:
                raise Rule('Invalid selection')
            return await edit(title(k, lang) + '\n' + guide(k, lang, m), kb([[(tr('ساخت روم', 'Create room'), f'create|{uid}|{k}|{n}|{m}')], [('↩', f'n|{cat}|{m}|{n}')]]))
        if op == 'create':
            if uid != p[0]:
                raise Rule(tr('از /play شروع کن.', 'Use /play.'))
            try:
                await q.edit_message_text('🎲 ' + title(p[1], lang))
            except TelegramError:
                return
            return await create(p[1], int(p[2]), p[3])
        if op != 'r' or len(p) != 4:
            raise Rule(tr('دکمه قدیمی است. /rooms', 'Expired button. /rooms'))
        key, rev, act, arg = p
        r = db.load(key)
        if not r or not r.chat or (group and group != r.chat):
            raise Rule(tr('روم در دسترس نیست.', 'Room unavailable.'))
        if act == 'join':
            r.check(rev == r.revision and group == r.chat)
            return await join(r)
        r.check(uid in r.players)
        if act == 'resume':
            r.check(r.phase != 'closed')
            await show(bot, r.key, group, controls(r, username=bot.username), new=True)
            return
        r.check(rev == r.revision, 'دکمه قدیمی است. /rooms', 'Expired button. /rooms')
        if act == 'manage':
            r.owner(uid)
            text, markup = panel(r)
            return await say(title(r.kind, r.lang) + ' · ' + r.key + '\n' + text, markup)
        if act == 'leave':
            r.check(arg == uid)
        if act in ('askleave', 'askkick', 'askclose', 'askback'):
            if act != 'askleave':
                r.owner(uid)
            return await confirm(r, act[3:], arg)
        if act == 'remind':
            r.owner(uid)
            r.check(r.active)
            from app.services.delivery import remind
            await remind(bot, r)
            return
        if act == 'dm' and group:
            raise Rule('🔒')
        if act == 'text':
            raise Rule('🔒')
        engine.action(r, uid, rev, act, arg, not group)
        db.save(r)
        if act in ('kick', 'leave'):
            removed = arg if act == 'kick' else uid
            await show(bot, key + ':dm', int(removed), None)
        if act in ('kick', 'leave', 'close', 'host', 'timer', 'switch', 'back'):
            try:
                await q.edit_message_reply_markup(reply_markup=None)
            except TelegramError:
                pass
        return await publish(bot, r)
    if cmd in ('start', 'play', 'games', 'party', 'quick'):
        return await say(*setup(lang, cmd if cmd in ('party', 'quick') else 'all'))
    if cmd == 'rooms':
        return await rooms()
    if cmd == 'join':
        if not args:
            return await rooms()
        room = db.load(digits(args).upper())
        if not room or room.chat != group:
            raise Rule(tr('روم در این گروه پیدا نشد.', 'Room not found in this group.'))
        return await join(room)
    if cmd == 'language' and group and (args in ('en', 'fa')):
        status = await bot.get_chat_member(group, int(uid))
        if status.status not in ('creator', 'administrator'):
            raise Rule('فقط مدیر گروه · Admin only')
        db.group(group, args)
        return await say('✅ ' + args)
    if cmd in ('secret', 'answer') and group:
        return await say(tr('این دستور فقط در پی‌وی است. پیام گروه را پاک کن.', 'DM only. Delete your group message.'))
    if cmd in ('secret', 'answer', 'guess', 'number', 'end', 'cancel', 'stop', 'leave') or (not cmd and digits(raw).isdecimal()):
        explicit = bool(cmd)
        if not cmd:
            cmd, args = ('number', raw)
        candidates = [r for r in db.rooms() if r.chat and uid in r.players and r.phase != 'closed' and (not group or r.chat == group)]
        key, _, rest = args.partition(' ')
        key = digits(key).upper()
        kind = {'secret': ['raaz'], 'answer': ['names', 'truths'], 'guess': ['who', 'charades', 'taboo'], 'number': ['number']}
        if cmd in kind:
            candidates = [r for r in candidates if r.active and r.kind in kind[cmd]]
        elif cmd != 'leave':
            candidates = [r for r in candidates if r.host == uid]
        if not group and not candidates:
            return
        if key in [r.key for r in candidates]:
            candidates = [r for r in candidates if r.key == key]
            args = rest
        elif cmd in ('secret', 'answer') or (args and cmd not in kind):
            raise Rule(tr('کد روم لازم است. /rooms', 'Provide room code. /rooms'))
        else:
            candidates = [r for r in candidates if r.chat == group]
        if not explicit and (not candidates):
            return
        if not explicit and len(candidates) > 1:
            return await rooms()
        if len(candidates) != 1:
            if not candidates:
                return await say(tr('بازی فعالی پیدا نشد. /rooms', 'No game found. /rooms'))
            return await say(tr('کد روم را بعد از دستور بگذار. برای دیدن کدها /rooms را در گروه بزن.', 'Include the room code. Use /rooms in the group.'))
        r = candidates[0]
        if cmd not in kind:
            return await confirm(r, 'leave' if cmd == 'leave' else 'close', '')
        engine.command(r, uid, cmd, args, not group)
        db.save(r)
        return await publish(bot, r)
    if group and (not cmd) and getattr(msg, 'reply_to_message', None):
        for r in db.rooms():
            if r.kind == 'spy' and r.chat == group and (r.phase == 'play') and (uid == r.state['order'][r.state['index']]) and (db.card(r.key, group) == msg.reply_to_message.message_id):
                engine.action(r, uid, r.revision, 'move', 'next')
                db.save(r)
                return await publish(bot, r)
