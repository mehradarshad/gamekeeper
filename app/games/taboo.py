import random
from assets.words import get_spy_word_pairs
from app.core.room import norm

def start(r):
    word, banned = random.choice(get_spy_word_pairs(r.lang))
    r.state = dict(actor=random.choice(r.ids), word=word, banned=banned)

def view(r, u):
    return ('💬 ' + r.players[r.state['actor']] + r.tr(' سرنخ بده. بقیه حدس بزنند.', ' give clues. Others guess.') + f'\n/guess {r.key} …', [[(r.tr('اعلام خطا توسط میزبان', 'Host calls foul'), 'foul')]])

def private(r, u):
    s = r.state
    return (f"🎯 {s['word']}\n🚫 {s['banned']}", []) if u == s['actor'] else ('', [])

def move(r, u, a):
    s = r.state
    if a == 'foul':
        r.owner(u)
        r.finish([], '🚫 ' + s['banned'], False)
    else:
        r.check(u != s['actor'] and norm(a) == norm(s['word']), 'دوباره حدس بزن.', 'Try again.')
        r.finish([u, s['actor']], '🎯 ' + s['word'])
