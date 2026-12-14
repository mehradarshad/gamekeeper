import asyncio
import logging
import time
from types import SimpleNamespace as S
from unittest.mock import AsyncMock
import pytest
from telegram.error import Forbidden
from app import database as db
from app.games.rps import rps_result
from app.games.xo import xo_has_winner
from app.core.room import norm, clean, Rule, digits
from app.games.catalog import options
from app.services.engine import action, create, join, expired, command, start
from app.services.delivery import publish
from app.handlers.router import route
from app.keyboards import controls
from assets import words
from main import build, SafeLog

def room(kind='number', n=2):
    r = create(kind, n, 'online', '1', 'A', 'fa', -40)
    for i in range(2, n + 1):
        join(r, str(i), str(i))
    return r

def test_banks():
    for bank, min_len in [(words.SPY_WORD_PAIRS_FA, 180), (words.SPY_WORD_PAIRS_EN, 140)]:
        assert len({frozenset((a.casefold(), b.casefold())) for a, b in bank if a != b}) == len(bank) >= min_len
    for bank in (words.ARTIST_WORDS_FA, words.ARTIST_WORDS_EN):
        for cat, _ in bank:
            assert len({w for c, w in bank if c == cat}) >= 5

def test_normalization():
    assert norm('  يخچال‌فريزر  ') == norm('یخچال فریزر')
    assert digits('۱۲۳٤٥٦') == '123456'
    assert len(clean('abc' * 30)) == 24

def test_classics():
    assert xo_has_winner(['x', '', '', '', 'x', '', '', '', 'x'], 'x')
    assert rps_result('paper', 'rock') == 1
    assert rps_result('rock', 'paper') == 2
    assert rps_result('rock', 'rock') == 0

def test_player_count():
    assert options(1) == ['quiz']
    assert 'mafia' not in options(5)
    assert 'xo' not in options(3)
    r = room('xo')
    assert '2/2' in controls(r)[0]
    db.register('3', 'Alice', 'en')
    with pytest.raises(Rule):
        join(r, '3', 'Alice')
    assert db.profile('3') == ('Alice', 'en')
    db.group(-1, 'fa')
    assert db.group(-1) == 'fa'

def test_host():
    r = room('spy', 3)
    for op in ('start', 'kick', 'host', 'close', 'timer', 'switch'):
        with pytest.raises(Rule):
            action(r, '2', r.revision, op, '1')
    with pytest.raises(Rule):
        action(r, '1', r.revision, 'switch', 'xo')
    action(r, '1', r.revision, 'host', '2')
    action(r, '2', r.revision, 'kick', '3')
    action(r, '2', r.revision, 'switch', 'xo')
    start(r)
    action(r, '2', r.revision, 'leave')
    assert r.host == '1' and r.phase == 'lobby'

def test_timer():
    r = room()
    action(r, '1', r.revision, 'timer', '60')
    start(r)
    assert expired(r, r.deadline)
    assert r.phase == 'lobby' and len(r.ids) == 2
    db.save(r)
    db.cleanup(time.time() + 100000)
    assert db.load(r.key)
    action(r, '1', r.revision, 'close')
    db.save(r)
    db.cleanup(time.time() + 100000)
    assert not db.load(r.key)

def test_invalid_numbers():
    r = room()
    start(r)
    for bad in ['0', '۱۰۰۱', '²', '3' * 3000]:
        with pytest.raises(Rule):
            command(r, '1', 'number', bad, False)
    assert r.state['count'] == 0 and r.state['turn'] == '1'

def test_stale_move():
    r = room('rps')
    start(r)
    old = r.revision
    for u in r.ids:
        action(r, u, old, 'move', 'rock')
    for u in r.ids:
        action(r, u, r.revision, 'again')
    with pytest.raises(Rule):
        action(r, '1', old, 'move', 'rock')
    assert not r.state['box']

def test_undeliverable():
    r = room('spy', 3)
    start(r)

    async def send(chat_id, **kw):
        if chat_id == 2:
            raise Forbidden('offline')
        return S(message_id=7)
    bot = S(send_message=send, username='dummy', edit_message_text=AsyncMock())
    asyncio.run(publish(bot, r))
    assert db.load(r.key).phase == 'lobby' and (not r.state)

def test_token_redaction():
    build()
    log = logging.LogRecord('x', 20, '', 1, '123456:offline_fixture', (), None)
    assert 'offline' not in SafeLog().format(log)

def test_private_flow():
    db.register('1', 'Alpha', 'fa')
    r = room('raaz', 3)
    start(r)
    db.save(r)
    bot = S(send_message=AsyncMock(return_value=S(message_id=10)), edit_message_text=AsyncMock(), username='dummy')
    ctx = S(user_data={}, bot=bot)

    def send(text):
        msg = S(text=text, reply_text=AsyncMock())
        up = S(effective_user=S(id=1), effective_chat=S(id=1), callback_query=None, effective_message=msg)
        asyncio.run(route(up, ctx))
    send(f'/secret {r.key} statement')
    send('unrelated')
    send(f'/secret {r.key} replacement')
    assert db.load(r.key).state['box'] == {'1': 'statement'}
    assert 'statement' not in controls(db.load(r.key))[0]

def test_result_resume():
    r = room('charades')
    start(r)
    db.save(r)
    saved = db.load(r.key)
    assert saved.state == r.state and saved.revision == r.revision
    assert saved.state['word'] not in controls(saved)[0].splitlines()

def test_reminders_private_and_limit():
    from app.services.delivery import remind
    r = room('rps')
    start(r)
    action(r, '1', r.revision, 'move', 'rock')
    bot = S(send_message=AsyncMock())
    asyncio.run(remind(bot, r))
    assert [c.kwargs['chat_id'] for c in bot.send_message.await_args_list] == [2]
    with pytest.raises(Rule):
        asyncio.run(remind(bot, r))

def test_twenty_players():
    r = room('quiz', 20)
    start(r)
    for _ in range(5):
        for i in r.ids:
            action(r, i, r.revision, 'move', '0')
    assert r.phase == 'finished'
    assert len(controls(r)[0]) < 4096

def test_block_plain_vote_button_in_text():
    r = room('raaz', 3)
    start(r)
    for i in r.ids:
        command(r, i, 'secret', 'content', True)
    with pytest.raises(Rule):
        command(r, '1', 'secret', '2', True)
    assert not r.state['box']

def test_legacy_migration():
    with db.db() as c:
        c.executescript('\n        CREATE TABLE games(code,host_id,status,game_type,origin_chat_id,spy_common_word,spy_spy_word,spy_id);\n        CREATE TABLE players(game_code,user_id,name,secret);\n        CREATE TABLE extra_game_state(game_code,payload);\n        CREATE TABLE guesses(id);\n        CREATE TABLE rounds(id);\n        CREATE TABLE spy_votes(id);\n        CREATE TABLE spy_ready(id);\n        INSERT INTO games VALUES(\'ABCD12\',1,\'playing\',\'rps\',NULL,NULL,NULL,NULL);\n        INSERT INTO players VALUES(\'ABCD12\',1,\'A\',NULL),(\'ABCD12\',2,\'B\',NULL);\n        INSERT INTO extra_game_state VALUES(\'ABCD12\',\'{"moves":{"1":"paper"}}\');\n        ')
    db.init()
    db.init()
    r = db.load('ABCD12')
    action(r, '2', r.revision, 'move', 'rock')
    assert r.winners == ['1']

def test_language_and_stats():
    r = room('xo')
    db.register('1', 'A', 'en')
    db.register('2', 'B', 'fa')
    for _ in range(4):
        r.reset()
        r.finish(['1'], '')
        db.save(r)
    assert db.stats('1') == (12, [4, 0, 0], 4, 4)
    assert db.ranking(-40, 7)[0][1] == 12
    assert not db.ranking(-42, 30)


def test_quiz_deck_and_party_prompts():
    from app.games.quiz import BANK
    from assets.words.party import TRUTHS, DARES
    assert len(BANK) == 100
    for language in (0, 1):
        assert len({q[language] for q in BANK}) == len(BANK)
        for question in BANK:
            assert len(set(question[language + 2].split('|'))) == 4
        for prompts in (TRUTHS, DARES):
            assert len({pair[language] for pair in prompts}) == 40
    r = room('quiz')
    for _ in range(20):
        r.reset()
        start(r)
    assert len(set(r.quiz_used)) == 100
    last_round = r.quiz_used[-5:]
    r.reset()
    start(r)
    assert not set(last_round).intersection(r.quiz_used[-5:])
    for prompt in ('truth', 'dare'):
        r = room('dare', 15)
        start(r)
        seen = set()
        while r.active:
            uid = r.state['turn']
            action(r, uid, r.revision, 'move', prompt)
            seen.add(r.state['prompt'])
            action(r, uid, r.revision, 'move', 'done')
        assert len(seen) == 15
