import random

def start(r):
    r.state = dict(order=random.sample(r.ids, len(r.ids)), box={}, index=0, score=dict.fromkeys(r.ids, 0))
    r.step('secret')

def view(r, u):
    s = r.state
    if r.phase == 'secret':
        return (r.tr('راز را فقط با دستور خصوصی بفرست. متن برای بازیکنان و در پایان همراه نام در روم نمایش داده می‌شود.', 'Submit privately. Players see the text and the room sees each author at the end.') + r.progress(), [])
    return (f"🔎 {s['index'] + 1}/{len(r.ids)} " + r.tr('حدس در پی‌وی', 'Guess in DM') + r.progress(), [])

def private(r, u):
    s = r.state
    if r.phase == 'secret':
        return (r.tr('فقط متن غیرحساس. در پایان با اسمت در روم نمایش داده می‌شود. پیام بعد از ثبت تغییر نمی‌کند.', 'Non-sensitive text only. Your name and text will be revealed to the room. Final once sent.') + f'\n/secret {r.key} ' + r.tr('متن', 'text'), [])
    owner = s['order'][s['index']]
    return (s['texts'][owner], [[(r.players[i], i)] for i in r.ids if i != u] + [[('⏭', 'pass')]])

def move(r, u, a):
    s = r.state
    if r.phase == 'secret':
        r.check(1 <= len(a.strip()) <= 180, '۱ تا ۱۸۰ نویسه', '1–180 characters')
        if r.collect(u, a):
            s['texts'] = s['box']
            s['box'] = {}
            r.step('vote')
        return
    r.check(a == 'pass' or (a in r.players and a != u))
    if r.collect(u, a):
        owner = s['order'][s['index']]
        for i, v in s['box'].items():
            s['score'][i] += int(v == owner)
        s['index'] += 1
        if s['index'] == len(r.ids):
            r.score(s['score'], '\n'.join((r.players[i] + ' · ' + s['texts'][i] for i in s['order'])))
        else:
            s['box'] = {}
            r.renew()
