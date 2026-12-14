"""Validate all actions against the current room, including old inline buttons."""
import time
from app.core.room import Room, Rule, code
from app.games.catalog import GAMES
from app import database as db

def create(kind, n, mode, uid, name, lang, chat=0):
    if mode not in ('live', 'online') or kind not in GAMES or (not GAMES[kind].low <= n <= GAMES[kind].high):
        raise Rule('تعداد یا حالت نامعتبر · Invalid setup')
    key = code()
    while db.load(key):
        key = code()
    return Room(key, kind, uid, chat, lang, mode, {uid: name}, n)

def join(r, u, name):
    r.check(r.phase == 'lobby' and u not in r.players, 'روم باز نیست یا قبلاً عضو شده‌ای.', 'Closed or already joined.')
    r.check(len(r.ids) < r.seats, 'روم پر است.', 'Full room.')
    names = {n.casefold() for n in r.players.values()}
    label = name
    i = 2
    while label.casefold() in names:
        label = f'{name[:20]} #{i}'
        i += 1
    r.players[u] = label

def start(r):
    r.check(r.phase == 'lobby')
    g = GAMES[r.kind]
    r.check(g.low <= len(r.ids) <= r.seats <= g.high, f'حداقل {g.low} نفر لازم است.', f'At least {g.low} players.')
    r.state = {}
    r.step('play')
    g.module.start(r)

def exit_room(r, u):
    if r.active or r.phase == 'finished':
        r.reset(r.tr('ترکیب عوض شد؛ دست جدید را شروع کنید.', 'Roster changed. Start a fresh round.'))
    del r.players[u]
    if not r.players:
        r.step('closed')
    else:
        if u == r.host:
            r.host = r.ids[0]
        r.renew()

def action(r, u, rev, op, arg='', private=False):
    r.check(r.revision == rev and r.phase != 'closed', 'دکمه قدیمی است. /rooms', 'Expired button. /rooms')
    r.check(u in r.players)
    if op == 'leave':
        exit_room(r, u)
    elif op == 'again':
        r.check(r.phase == 'finished' and u not in r.replay)
        r.replay.append(u)
        if len(r.replay) == len(r.ids):
            r.reset()
            start(r)
    elif op in ('move', 'dm', 'text'):
        r.check(r.active)
        r.check(not r.deadline or time.time() < r.deadline, 'زمان تمام شد.', 'Time expired.')
        if op == 'dm':
            r.check(private)
        if op != 'text':
            fn = getattr(GAMES[r.kind].module, 'private', None) if op == 'dm' else GAMES[r.kind].module.view
            r.check(fn and any((arg == a for row in fn(r, u)[1] for _, a in row)))
        GAMES[r.kind].module.move(r, u, arg)
    else:
        r.owner(u)
        if op == 'start':
            start(r)
        elif op == 'close':
            target = r.state.get('target')
            r.reset()
            r.step('closed')
            if target:
                r.notice = r.tr('عدد مخفی ', 'Hidden number ') + str(target)
        elif op == 'host':
            r.check(arg in r.players)
            r.host = arg
            r.renew()
        elif op == 'kick':
            r.check(arg in r.players and arg != u)
            exit_room(r, arg)
        elif op == 'back':
            r.reset()
        elif op == 'timer':
            r.check(arg in ('0', '30', '60', '120', '300'))
            r.seconds = int(arg)
            r.renew()
        elif op == 'switch':
            r.check(r.phase == 'lobby' and arg in GAMES)
            g = GAMES[arg]
            r.check(len(r.ids) <= g.high)
            r.seats = max(g.low, min(r.seats, g.high))
            r.kind = arg
            r.renew()
        else:
            r.check(False)

def command(r, u, cmd, text, private):
    required = {'secret': ('raaz',), 'answer': ('names', 'truths'), 'number': ('number',), 'guess': ('who', 'charades', 'taboo')}
    r.check(r.kind in required.get(cmd, ()) and r.active and text.strip())
    if cmd in ('secret', 'answer'):
        r.check(private and r.phase == ('secret' if cmd == 'secret' else 'play'))
    if cmd == 'guess':
        r.check(not (r.kind in ('taboo', 'charades') and u == r.state['actor']))
        r.check(r.kind != 'taboo' or text != 'foul')
    action(r, u, r.revision, 'text', text.strip(), private)

def expired(r, now):
    if r.phase in ('closed', 'finished'):
        return False
    if r.deadline and now >= r.deadline:
        r.reset(r.tr('⏳ زمان تمام شد؛ بازیکنان و میزبان حفظ شدند.', '⏳ Time expired. Players and host retained.'))
        return True
    if now - r.touched >= 86400:
        if r.active:
            r.reset(r.tr('دست پس از یک روز بی‌فعالیتی متوقف شد.', 'Round paused after 24 hours of inactivity.'))
        else:
            r.step('closed')
        return True
    return False
