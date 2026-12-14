import random
from assets.words import get_charades_words
from app.core.room import norm

def start(r):
    r.state = dict(actor=random.choice(r.ids), word=random.choice(get_charades_words(r.lang)))

def view(r, u):
    return ('❓ ' + r.players[r.state['actor']] + r.tr(' سؤال بله/خیر بپرس.', ' ask yes/no questions.') + f'\n/guess {r.key} …', [])

def private(r, u):
    return ('🔐 ' + r.state['word'], []) if u != r.state['actor'] else ('', [])

def move(r, u, a):
    r.check(u == r.state['actor'] and norm(a) == norm(r.state['word']), 'فقط حدس درست بازیکن منتخب پذیرفته می‌شود.', 'Only the chosen player can guess correctly.')
    r.finish([u], a)
