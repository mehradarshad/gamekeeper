import random
from app.core.room import digits

def start(r):
    r.state = dict(turn=r.host, target=random.randint(1, 1000), low=1, high=1000, count=0)

def view(r, u):
    s = r.state
    return (f"🎯 {r.players[s['turn']]}   {s['low']} … {s['high']}\n/number {r.key} " + r.tr('عدد', 'number'), [])

def move(r, u, a):
    r.turn(u)
    a = digits(a)
    s = r.state
    r.check(a.isascii() and a.isdecimal() and (len(a) <= 4) and (s['low'] <= int(a) <= s['high']), 'در بازهٔ فعلی حدس بزن.', 'Guess within the current range.')
    n = int(a)
    s['count'] += 1
    if n == s['target']:
        r.finish([u], f"🎯 {n} · ×{s['count']}")
        return
    if n < s['target']:
        s['low'] = n + 1
    else:
        s['high'] = n - 1
    r.notice = f'{r.players[u]} · {n} ' + ('⬆️' if n < s['target'] else '⬇️')
    r.next()
