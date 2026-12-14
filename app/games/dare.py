import random
from assets.words.party import TRUTHS, DARES

def start(r):
    r.state = dict(turn=random.choice(r.ids), left=len(r.ids))

def view(r, u):
    s = r.state
    options = [(r.tr('حقیقت', 'Truth'), 'truth'), (r.tr('جرئت', 'Dare'), 'dare')] if 'prompt' not in s else [('✅', 'done')]
    return ('🎤 ' + r.players[s['turn']] + '\n' + s.get('prompt', ''), [options + [('⏭', 'pass')]])

def move(r, u, a):
    r.turn(u)
    s = r.state
    if a in ('truth', 'dare'):
        r.check('prompt' not in s)
        prompts = TRUTHS if a == 'truth' else DARES
        used = s.setdefault(a, [])
        available = [i for i in range(len(prompts)) if i not in used]
        index = random.choice(available)
        used.append(index)
        s['prompt'] = r.tr(*prompts[index])
        r.renew()
        return
    r.check(a == 'pass' or (a == 'done' and 'prompt' in s))
    s.pop('prompt', None)
    s['left'] -= 1
    if s['left']:
        r.next()
    else:
        r.finish([], r.tr('همه نوبت داشتند.', 'Everyone had a turn.'), False)
