import random
from assets.words import get_spy_word_pairs

def start(r):
    a, b = random.sample(random.choice(get_spy_word_pairs(r.lang)), 2)
    order = random.sample(r.ids, len(r.ids))
    r.state = dict(spy=random.choice(r.ids), word=a, other=b, order=order, index=0, box={})

def private(r, u):
    s = r.state
    if r.phase == 'vote':
        return (r.tr('رأی مخفی', 'Secret vote'), [[(r.players[i], i)] for i in r.ids if i != u])
    return ('🔐 ' + (s['other'] if u == s['spy'] else s['word']), [[(r.tr('آماده‌ام', 'Ready'), 'ready')]])

def view(r, u):
    s = r.state
    if r.phase == 'vote':
        return (r.tr('رأی در پی‌وی', 'Vote in DM') + r.progress(), [])
    return (r.tr('یک سرنخ بده و نوبت را رد کن. برای رأی‌گیری در پی‌وی آماده شو.', 'Give a clue and pass. Mark ready in DM.') + '\n🎙 ' + r.players[s['order'][s['index']]] + r.progress(), [[(r.tr('نفر بعد', 'Pass'), 'next')]])

def move(r, u, a):
    s = r.state
    if r.phase == 'vote':
        r.check(a in r.players and a != u)
        if r.collect(u, a):
            win = r.leaders() == [s['spy']]
            r.finish([i for i in r.ids if (i != s['spy']) == win], f"🕵️ {r.players[s['spy']]} · {s['other']}\n👥 {s['word']}")
    elif a == 'next':
        r.check(u in (s['order'][s['index']], r.host))
        s['index'] = (s['index'] + 1) % len(r.players)
        r.renew()
    else:
        r.check(a == 'ready')
        if r.collect(u, True):
            s['box'] = {}
            r.step('vote')
