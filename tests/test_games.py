import pytest
import itertools
from app.core.room import Rule
from app.games.catalog import GAMES
from app.services.engine import create, join, action, command
from app.keyboards import controls
from app import database as db

@pytest.mark.parametrize('kind,mode,lang,chat', list(itertools.product(GAMES, ['live', 'online'], ['fa', 'en'], [0, -555])))
def test_round(kind, mode, lang, chat):
    g = GAMES[kind]
    n = max(2, g.low)
    r = create(kind, n, mode, '1', 'A', lang, chat)
    for i in range(2, n + 1):
        join(r, str(i), str(i))
    ids = r.ids

    def choose(u, a, private=False):
        card = controls(r, u, private)
        assert any((b.callback_data.endswith('|' + a) for row in card[1].inline_keyboard for b in row))
        action(r, u, r.revision, 'dm' if private else 'move', a, private)
    action(r, '1', r.revision, 'start')
    s = r.state
    for u in ids:
        controls(r, u, True)
    controls(r)
    if kind == 'spy':
        for u in s['order']:
            choose(u, 'next')
        for u in ids:
            choose(u, 'ready', True)
        for i, u in enumerate(ids):
            choose(u, ids[(i + 1) % n], True)
        assert r.winners == [s['spy']]
    elif kind == 'raaz':
        for u in ids:
            command(r, u, 'secret', 'sensitive-' + u, True)
        for owner in s['order']:
            for u in ids:
                choose(u, 'pass' if u == owner else owner, True)
        assert 'sensitive-' in r.result
    elif kind == 'fake':
        for u in ids:
            choose(u, 'next')
        choose('1', 'vote')
        for i, u in enumerate(ids):
            choose(u, s['fake'] if u != s['fake'] else ids[(i + 1) % n], True)
        choose(s['fake'], str(s['options'].index(s['word'])), True)
    elif kind == 'charades':
        choose(s['actor'], 'skip', True)
        guesser = next((u for u in ids if u != s['actor']))
        if mode == 'live':
            choose(s['actor'], 'ok' + guesser, True)
        else:
            command(r, guesser, 'guess', s['word'], False)
    elif kind == 'number':
        command(r, '1', 'number', str(s['target']), False)
    elif kind == 'rps':
        choose('1', 'rock')
        choose('2', 'paper')
    elif kind == 'xo':
        for i, m in enumerate('03142'):
            choose(ids[i % 2], m)
    elif kind == 'truths':
        command(r, s['actor'], 'answer', 'a|b|c', True)
        for u in ids:
            if u != s['actor']:
                choose(u, str(s['choices'].index('c')))
    elif kind == 'names':
        for u in ids:
            command(r, u, 'answer', '|'.join((s['letter'] + suffix for suffix in 'abc')), True)
        choose('1', 'done')
    elif kind == 'dare':
        for u in ids:
            choose(s['turn'], 'truth')
            choose(s['turn'], 'done')
    elif kind in ('taboo', 'who'):
        u = s['actor'] if kind == 'who' else next((u for u in ids if u != s['actor']))
        command(r, u, 'guess', s['word'], False)
    elif kind == 'quiz':
        for _ in range(5):
            for u in ids:
                choose(u, str(s['choices'].index(s['correct'])))
    elif kind == 'mafia':
        from app.games.mafia import actors
        while r.active:
            for u in actors(s):
                target = next((i for i in s['alive'] if i not in s['team'] and i != s['detective']))
                choose(u, target, True)
            choose('1', 'vote')
            top = next((i for i in s['alive'] if i in s['team']))
            for u in list(s['alive']):
                choose(u, top if u != top else next((i for i in s['alive'] if i != top)), True)
    assert r.phase == 'finished' and (not r.state)
    controls(r)
    db.save(r)
    db.save(r)
    assert sum(db.stats('1')[1]) == int(kind != 'dare')
    with db.db() as c:
        assert 'sensitive-' not in c.execute('SELECT body FROM rooms').fetchone()[0]
    prev = r.revision
    for u in ids:
        action(r, u, r.revision, 'again')
    assert r.active and prev != r.revision
    with pytest.raises(Rule):
        action(r, '1', prev, 'close')
