import random
from assets.words import get_charades_words
from app.core.room import norm

def start(r):
    w = random.choice(get_charades_words(r.lang))
    r.state = dict(actor=random.choice(r.ids), word=w, used=[w])

def view(r, u):
    return ('🎭 ' + r.players[r.state['actor']] + '\n/guess ' + r.key + r.tr(' پاسخ', ' answer'), [])

def private(r, u):
    s = r.state
    if u != s['actor']:
        return ('', [])
    rows = [[(r.tr('تعویض کلمه', 'Skip'), 'skip')]]
    if r.mode == 'live':
        rows += [[(r.tr('درست گفت · ', 'Correct · ') + r.players[i], 'ok' + i)] for i in r.ids if i != u]
    return ('🔐 ' + s['word'], rows)

def move(r, u, a):
    s = r.state
    if u == s['actor']:
        if a == 'skip':
            bank = get_charades_words(r.lang)
            choices = [w for w in bank if w not in s['used']]
            if not choices:
                s['used'] = [s['word']]
                choices = [w for w in bank if w != s['word']]
            s['word'] = random.choice(choices)
            s['used'].append(s['word'])
            r.renew()
            return
        r.check(r.mode == 'live' and a.startswith('ok') and (a[2:] in r.players) and (a[2:] != u))
        u = a[2:]
    else:
        r.check(norm(a) == norm(s['word']), 'دوباره حدس بزن.', 'Try again.')
    r.finish([u], '🎭 ' + s['word'])
