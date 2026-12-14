import random
import json
from app.core.config import ROOT

BANK = json.loads((ROOT / 'assets/words/trivia.json').read_text())

def question(r):
    s = r.state
    fa, en, x, y = BANK[s['queue'].pop()]
    answers = r.tr(x, y).split('|')
    s.update(q=r.tr(fa, en), choices=random.sample(answers, 4), correct=answers[0], box={})
    r.renew()

def start(r):
    remaining = sorted(set(range(len(BANK))) - set(r.quiz_used))
    if len(remaining) < 5:
        r.quiz_used = r.quiz_used[-5:]
        remaining = sorted(set(range(len(BANK))) - set(r.quiz_used))
    queue = random.sample(remaining, 5)
    r.quiz_used.extend(queue)
    r.state = dict(queue=queue, scores=dict.fromkeys(r.ids, 0))
    question(r)

def view(r, u):
    s = r.state
    return (f"{5 - len(s['queue'])}/5 · {s['q']}" + r.progress(), [[(v, str(i))] for i, v in enumerate(s['choices'])])

def move(r, u, a):
    r.check(a in list('0123'))
    s = r.state
    if r.collect(u, s['choices'][int(a)]):
        for i, v in s['box'].items():
            s['scores'][i] += int(v == s['correct'])
        r.notice = '✅ ' + s['correct']
        if s['queue']:
            question(r)
        else:
            r.score(s['scores'], r.notice)
        if len(r.ids) == 1 and (not r.active):
            r.ranked = False
