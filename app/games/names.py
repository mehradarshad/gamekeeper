import random
from app.core.room import norm

def start(r):
    r.state = dict(letter=random.choice(r.tr('سمناپربکد', 'ABCDMRS')), box={})

def view(r, u):
    if r.phase == 'review':
        return (r.tr('میزبان پاسخ‌های نامعتبر را حذف و امتیازها را تأیید کند.', 'Host, exclude invalid submissions and confirm.') + '\n' + '\n'.join((r.players[i] + ' · ' + ' | '.join(p) for i, p in r.state['box'].items())), [[(r.tr('رد ', 'Exclude ') + r.players[i], i)] for i in r.state['box']] + [[('✅', 'done')]])
    return ('🔤 ' + r.state['letter'] + r.tr(' · پاسخ در پی‌وی، سپس بررسی در روم', ' · DM answers, reviewed in room') + r.progress(), [])

def private(r, u):
    return (f'/answer {r.key} ' + r.tr('اسم | شهر | خوراکی', 'name | city | food'), []) if r.phase == 'play' else ('', [])

def move(r, u, a):
    s = r.state
    if r.phase == 'play':
        parts = [p.strip() for p in a.split('|')]
        r.check(len(parts) == 3 and all((len(p) <= 24 and norm(p).startswith(norm(s['letter'])) for p in parts)))
        if r.collect(u, parts):
            r.step('review')
        return
    r.owner(u)
    box = s['box']
    if a != 'done':
        r.check(a in box)
        del box[a]
        r.renew()
        return
    scores = dict.fromkeys(r.ids, 0)
    for i, parts in box.items():
        scores[i] = sum((10 if sum((norm(p[k]) == norm(v) for p in box.values())) == 1 else 5 for k, v in enumerate(parts)))
    r.score(scores, '🔤 ' + s['letter'])
