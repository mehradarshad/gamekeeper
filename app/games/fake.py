import random
from assets.words import get_artist_words

def start(r):
    category, word = random.choice(get_artist_words(r.lang))
    r.state = dict(fake=random.choice(r.ids), category=category, word=word, box={}, turn=r.ids[0], count=0)

def view(r, u):
    s = r.state
    if r.phase == 'vote':
        return (r.tr('رأی در پی‌وی', 'Vote in DM') + r.progress(), [])
    if r.phase == 'guess':
        return ('🎨 ' + r.players[s['fake']] + r.tr(' در حال حدس است', ' is guessing'), [])
    return ('✏️ ' + r.players[s['turn']] + r.tr(' یک خط به نقاشی اضافه کن.', ' add one stroke.'), [[(r.tr('بعدی', 'Next'), 'next'), (r.tr('رأی‌گیری', 'Vote'), 'vote')]])

def private(r, u):
    s = r.state
    if r.phase == 'vote':
        return ('🗳', [[(r.players[i], i)] for i in r.ids if i != u])
    if r.phase == 'guess' and u == s['fake']:
        return ('❓', [[(v, str(i))] for i, v in enumerate(s['options'])])
    return ('🔐 ' + s['category'] + ' · ' + (r.tr('هنرمند جعلی', 'Fake artist') if u == s['fake'] else s['word']), [])

def move(r, u, a):
    s = r.state
    if r.phase == 'play':
        if a == 'next':
            r.check(u in (s['turn'], r.host))
            s['count'] += 1
            r.next()
        else:
            r.owner(u)
            r.check(a == 'vote' and s['count'] >= len(r.ids), 'اول یک دور نقاشی کنید.', 'Complete one drawing round first.')
            r.step('vote')
        return
    if r.phase == 'vote':
        r.check(a in r.players and a != u)
        if not r.collect(u, a):
            return
        if r.leaders() == [s['fake']]:
            decoys = list({w for cat, w in get_artist_words(r.lang) if cat == s['category'] and w != s['word']})
            s['box'] = {}
            s['options'] = random.sample(decoys, 3) + [s['word']]
            random.shuffle(s['options'])
            r.step('guess')
            return
        escaped = True
    else:
        r.check(u == s['fake'] and a in list('0123'))
        escaped = s['options'][int(a)] == s['word']
    r.finish([i for i in r.ids if (i == s['fake']) == escaped], f"🎨 {r.players[s['fake']]} · {s['word']}")
