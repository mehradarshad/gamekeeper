import random

def start(r):
    r.state = dict(actor=random.choice(r.ids), box={})

def view(r, u):
    s = r.state
    if r.phase == 'play':
        return ('🎙 ' + r.players[s['actor']] + r.tr(' سه جمله را خصوصی بفرست.', ' send three statements by DM.'), [])
    return (r.tr('کدام دروغ است؟', 'Which is false?') + f" ({len(s['box'])}/{len(r.ids) - 1})" + '\n' + '\n'.join((f'{i + 1}. {a}' for i, a in enumerate(s['choices']))), [[(str(i + 1), str(i)) for i in range(3)]])

def private(r, u):
    if r.phase == 'play' and u == r.state['actor']:
        return (f'/answer {r.key} ' + r.tr('واقعیت اول | واقعیت دوم | دروغ\nهر سه متن در روم نمایش داده می‌شوند.', 'fact | fact | lie\nAll three will be shared.'), [])
    return ('', [])

def move(r, u, a):
    s = r.state
    others = [i for i in r.ids if i != s['actor']]
    if r.phase == 'play':
        parts = [p.strip() for p in a.split('|')]
        r.check(u == s['actor'] and len(parts) == len(set(parts)) == 3 and all((0 < len(p) <= 120 for p in parts)))
        s['choices'] = random.sample(parts, 3)
        s['lie'] = parts[-1]
        r.step('vote')
    else:
        r.check(a in list('012'))
        if r.collect(u, s['choices'][int(a)], others):
            r.finish([i for i, v in s['box'].items() if v == s['lie']] or [s['actor']], '🤥 ' + s['lie'])
