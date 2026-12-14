"""One doctor, one detective, and a minority Mafia team. All actions are private."""
import random

def start(r):
    order = random.sample(r.ids, len(r.ids))
    r.state = dict(doctor=order[0], detective=order[1], team=order[2:2 + len(order) // 3], alive=r.ids, box={}, night=1, info='')
    r.step('night')

def actors(s):
    return [i for i in s['alive'] if i in s['team'] + [s['doctor'], s['detective']]]

def view(r, u):
    s = r.state
    label = {'night': r.tr('شب · نقش‌های ویژه در پی‌وی اقدام کنند', 'Night · special roles act in DM'), 'day': r.tr('روز · بحث آزاد', 'Day · discuss'), 'vote': r.tr('رأی در پی‌وی', 'Vote by DM')}[r.phase]
    return (f"{s['night']} · {label}\n👥 " + r.names(s['alive']), [[(r.tr('شروع رأی', 'Vote'), 'vote')]] if r.phase == 'day' else [])

def private(r, u):
    s = r.state
    if u not in s['alive']:
        return (r.tr('حذف شدی.', 'Eliminated.'), [])
    targets = []
    if u in s['team']:
        role = r.tr('مافیا · انتخاب قربانی', 'Mafia · choose victim') + '\n' + r.names(s['team'])
        targets = [i for i in s['alive'] if i not in s['team']]
    elif u == s['doctor']:
        role = r.tr('پزشک · نجات', 'Doctor · save')
        targets = s['alive']
    elif u == s['detective']:
        role = r.tr('کارآگاه · استعلام', 'Detective · inspect') + '\n' + s['info']
        targets = [i for i in s['alive'] if i != u]
    else:
        role = r.tr('شهروند', 'Citizen')
    if r.phase == 'day':
        targets = []
    if r.phase == 'vote':
        targets = [i for i in s['alive'] if i != u]
    return ('🔐 ' + role, [[(r.players[i], i)] for i in targets])

def move(r, u, a):
    s = r.state
    if r.phase == 'day':
        r.owner(u)
        r.check(a == 'vote')
        r.step('vote')
        return
    r.check(a in [row[0][1] for row in private(r, u)[1]])
    night = r.phase == 'night'
    if not r.collect(u, a, actors(s) if night else s['alive']):
        return
    box = s['box']
    if night:
        if s['detective'] in box:
            i = box[s['detective']]
            s['info'] = r.players[i] + (' 🕶' if i in s['team'] else ' 🏙')
        s['box'] = {i: v for i, v in box.items() if i in s['team']}
    top = r.leaders()
    out = top[0] if len(top) == 1 else None
    if night and box.get(s['doctor']) == out:
        out = None
    if out:
        s['alive'].remove(out)
    result = '🚪 ' + r.players[out] if out else r.tr('کسی حذف نشد.', 'No elimination.')
    mafia = len(set(s['alive']) & set(s['team']))
    if mafia == 0 or mafia * 2 >= len(s['alive']):
        r.finish([i for i in r.ids if (i in s['team']) == bool(mafia)], result + '\n🕶 ' + r.names(s['team']))
        return
    s['box'] = {}
    if not night:
        s['night'] += 1
    r.step('day' if night else 'night')
    r.notice = result
