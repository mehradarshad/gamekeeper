"""Private GameKeeper rooms. All operations run under the bot's room lock."""
import hashlib
import hmac
import json
import re
import time
from urllib.parse import parse_qsl

from app import database as db
from app.core import config
from app.core.room import Rule, clean, digits
from app.games.catalog import GAMES
from app.services import engine

# Show the reveal to polling participants without storing private answers on disk.
reveals = {}


def expire_reveals(now):
    for match, (expiry, _) in list(reveals.items()):
        if expiry <= now:
            del reveals[match]



def authenticate(raw):
    """Only Telegram's signed launch data establishes the player's identity."""
    try:
        pairs = parse_qsl(raw, strict_parsing=True, max_num_fields=40)
        fields = dict(pairs)
        if not config.TOKEN or len(fields) != len(pairs):
            return None
        signature = fields.pop('hash')
        check = '\n'.join(f'{key}={fields[key]}' for key in sorted(fields))
        key = hmac.digest(b'WebAppData', config.TOKEN.encode(), 'sha256')
        expected = hmac.new(key, check.encode(), 'sha256').hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        if not -60 <= time.time() - int(fields['auth_date']) <= 21600:
            return None
        user = json.loads(fields['user'])
        uid = user['id']
        if type(uid) is int and 0 < uid < 2**53 and not user.get('is_bot'):
            return str(uid)
    except (ValueError, KeyError, TypeError, RecursionError):
        return None


def submitted(r, uid):
    return r.phase not in ('day', 'review') and uid in r.state.get('box', {})


def public_actions(r, uid):
    """Limit visible controls to moves the viewer may take."""
    text, rows = GAMES[r.kind].module.view(r, uid)
    s = r.state
    host = uid == r.host
    if r.kind in ('charades', 'who', 'taboo', 'number'):
        text = text.split('\n/')[0]
    if r.kind == 'spy' and r.phase == 'play':
        turn = s['order'][s['index']]
        text = r.tr('نوبت سرنخ دادن', 'Give a clue') + ' · ' + r.players[turn] + r.progress()
        if uid != turn and not host:
            rows = []
    elif r.kind == 'fake' and r.phase == 'play':
        allowed = set()
        if host or uid == s['turn']:
            allowed.add('next')
        if host and s['count'] >= len(r.ids):
            allowed.add('vote')
        rows = [[pair for pair in row if pair[1] in allowed] for row in rows]
    elif r.kind in ('mafia', 'names', 'taboo') and not host:
        rows = []
    elif r.kind == 'dare' and uid != s['turn']:
        rows = []
    elif r.kind == 'truths' and s['actor'] == uid:
        rows = []
    if r.kind == 'names' and r.phase == 'play':
        text = r.tr('حرف این دور', 'Starting letter') + ' · ' + s['letter'] + r.progress()
    if r.kind == 'truths' and r.phase == 'play':
        text = r.players[s['actor']] + r.tr(' سه جمله بنویس. هر سه در روم نمایش داده می‌شوند.', ' enter three statements. All three are shared.')
    if r.kind == 'raaz' and r.phase == 'secret':
        text = r.tr('راز غیرحساس بنویس. در پایان همه متن و نامت را می‌بینند.', 'Enter a harmless secret. Everyone will see your name and text at the end.') + r.progress()
    if r.phase == 'vote' and r.kind in ('spy', 'fake', 'mafia'):
        text = r.tr('رأی‌گیری مخفی', 'Secret vote') + (r.progress() if r.kind != 'mafia' else '\n' + r.names(s['alive']))
    if r.kind == 'mafia' and r.phase == 'night':
        text = r.tr('شب ', 'Night ') + str(s['night']) + '\n' + r.names(s['alive'])
    if r.kind == 'raaz' and r.phase == 'vote':
        text = r.tr('این راز مال کیه؟ ', 'Whose secret? ') + str(s['index'] + 1) + '/' + str(len(r.ids)) + r.progress()
    if submitted(r, uid) and r.kind in ('quiz', 'rps', 'truths'):
        rows = []
    return text, rows


def text_command(r, uid):
    if submitted(r, uid):
        return None
    s = r.state
    if r.kind == 'raaz' and r.phase == 'secret':
        return 'secret'
    if r.phase != 'play':
        return None
    if r.kind == 'names' or (r.kind == 'truths' and s['actor'] == uid):
        return 'answer'
    if r.kind == 'number' and uid == s['turn']:
        return 'number'
    if r.kind in ('charades', 'taboo') and uid != s['actor']:
        return 'guess'
    if r.kind == 'who' and uid == s['actor']:
        return 'guess'


def private_actions(r, uid):
    fn = getattr(GAMES[r.kind].module, 'private', None)
    if not fn or r.kind in ('names', 'truths') or (r.kind == 'raaz' and r.phase == 'secret'):
        return '', []
    text, rows = fn(r, uid)
    return text, [] if submitted(r, uid) else rows


def allowed_rows(r, uid, op):
    if not r.active:
        return []
    if op == 'dm':
        return private_actions(r, uid)[1]
    return public_actions(r, uid)[1]


def choices(r, uid, rows):
    # The browser posts coordinates, never a Telegram ID or an arbitrary move.
    return [[dict(label=label, disabled=r.kind == 'xo' and
                  (r.state['turn'] != uid or label != '▫️')) for label, _ in row] for row in rows]


def snapshot(r, uid):
    r.check(uid in r.players and not r.chat and r.mini and r.phase != 'closed')
    data = dict(key=r.key, game=r.kind, phase=r.phase, rev=r.revision, lang=r.lang,
                mode=r.mode, seats=r.seats, host=r.host == uid, seconds=r.seconds,
                deadline=r.deadline, notice=r.notice, players=[
                    dict(name=r.players[i], me=i == uid, host=i == r.host) for i in r.ids])
    if r.phase == 'finished':
        expire_reveals(time.time())
        result = reveals.get(r.match, (0, r.result))[1]
        data.update(result=result, winners=[r.players[i] for i in r.winners],
                    replay=len(r.replay), ready=uid in r.replay)
    if r.active:
        text, rows = public_actions(r, uid)
        secret, private_rows = private_actions(r, uid)
        data.update(text=text, rows=choices(r, uid, rows), secret=secret,
                    private=choices(r, uid, private_rows), input=text_command(r, uid),
                    submitted=submitted(r, uid))
        if r.kind == 'fake':
            data.update(lines=r.state.get('lines', []),
                        draw=r.phase == 'play' and uid == r.state['turn'])
        if r.mode == 'online' and (r.kind != 'mafia' or
                                   (r.phase == 'day' and uid in r.state['alive'])):
            data['chat'] = r.state.get('messages', [])
    return data


def home(uid):
    return dict(rooms=[dict(key=r.key, game=r.kind, phase=r.phase, count=len(r.ids),
                            seats=r.seats, mode=r.mode)
                       for r in db.rooms() if r.mini and not r.chat and
                       uid in r.players and r.phase != 'closed'])


def apply(r, uid, data):
    op = data['op']
    arg = data.get('arg', '')
    r.check(isinstance(arg, str) and len(arg) <= 500)
    r.check(data.get('rev') == r.revision, 'مرحله عوض شد. دوباره انتخاب کن.', 'Phase changed. Choose again.')
    if op in ('dm', 'move'):
        rows = allowed_rows(r, uid, op)
        i, j = data.get('row'), data.get('col')
        r.check(type(i) is int and type(j) is int and 0 <= i < len(rows) and 0 <= j < len(rows[i]))
        arg = rows[i][j][1]
    elif op == 'submit':
        cmd = text_command(r, uid) if r.active else None
        r.check(cmd and arg.strip())
        engine.command(r, uid, cmd, arg.strip(), True)
        return
    elif op in ('host', 'kick'):
        seat = data.get('seat')
        r.check(type(seat) is int and 0 <= seat < len(r.ids))
        arg = r.ids[seat]
    elif op == 'chat':
        r.check(r.active and r.mode == 'online' and 0 < len(arg.strip()) <= 280)
        if r.kind == 'mafia':
            r.check(r.phase == 'day' and uid in r.state['alive'])
        messages = r.state.setdefault('messages', [])
        messages.append([r.players[uid], arg.strip()])
        del messages[:-30]
        return
    elif op == 'draw':
        r.check(r.kind == 'fake' and r.phase == 'play' and uid == r.state['turn'])
        points = data.get('points')
        r.check(isinstance(points, list) and 4 <= len(points) <= 256 and len(points) % 2 == 0)
        r.check(all(type(n) is int and 0 <= n <= 1000 for n in points))
        lines = r.state.setdefault('lines', [])
        r.check(len(lines) < 120)
        lines.append(points)
        op, arg = 'move', 'next'
    else:
        r.check(op in ('start', 'again', 'timer', 'switch', 'back', 'close', 'leave'))
    engine.action(r, uid, r.revision, op, arg, True)


def dispatch(uid, data):
    op = data.get('op')
    if op == 'language':
        name, _ = db.profile(uid)
        if not name or data.get('lang') not in ('fa', 'en'):
            raise Rule('Invalid language')
        db.register(uid, name, data['lang'])
        return dict(lang=data['lang'])
    if op in ('profile', 'save_profile'):
        if op == 'save_profile':
            label, lang, avatar = data.get('name'), data.get('lang'), data.get('avatar')
            if not isinstance(label, str) or not clean(label) or len(label.strip()) > 24:
                raise Rule('نامی بین ۱ تا ۲۴ نویسه بنویس. · Enter a name of 1–24 characters.')
            if lang not in ('fa', 'en') or not isinstance(avatar, str) or avatar not in GAMES:
                raise Rule('انتخاب نامعتبر · Invalid profile')
            db.register(uid, clean(label), lang, avatar)
        return dict(profile=db.player_summary(uid), support=config.SUPPORT)
    if op == 'ranking':
        days = data.get('days')
        if type(days) is not int or days not in (7, 30):
            raise Rule('بازهٔ نامعتبر · Invalid period')
        return dict(ranking=db.ranking(0, days, viewer=uid), days=days)
    if op == 'home':
        return home(uid)
    name, lang = db.profile(uid)
    if not name or not lang:
        raise Rule('اول نامت را در پروفایل ثبت کن. · Save your display name in Profile first.')
    if op == 'create':
        kind, n = data.get('game'), data.get('players')
        request = data.get('request')
        if not isinstance(request, str) or not re.fullmatch('[a-f0-9]{32}', request):
            raise Rule('Invalid request')
        token = hashlib.sha256(f'{uid}:{request}'.encode()).hexdigest()
        for room in db.rooms():
            if room.mini == token:
                return snapshot(room, uid)
        if not isinstance(kind, str) or type(n) is not int:
            raise Rule('Invalid setup')
        lang = data['lang'] if data.get('lang') in ('fa', 'en') else lang
        r = engine.create(kind, n, data.get('mode'), uid, name, lang)
        r.mini = token
        db.save(r)
        return snapshot(r, uid)
    key = data.get('key')
    if not isinstance(key, str) or len(key) != 6:
        raise Rule('کد شش‌حرفی را وارد کن. · Enter a six-character code.')
    r = db.load(digits(key).upper())
    if not r or r.chat or not r.mini or r.phase == 'closed' or (op != 'join' and uid not in r.players):
        return dict(gone=True)
    if engine.expired(r, int(time.time())):
        db.save(r)
        if r.phase == 'closed':
            return dict(gone=True)
    if op == 'join':
        if uid not in r.players:
            engine.join(r, uid, name)
            r.renew()
            db.save(r)
    elif op != 'state':
        was_active = r.active
        apply(r, uid, data)
        db.save(r)
        if was_active and r.phase == 'finished' and r.kind in ('truths', 'raaz'):
            reveals[r.match] = (time.time() + 300, r.result)
    if r.phase == 'closed' or uid not in r.players:
        return dict(gone=True)
    return snapshot(r, uid)
