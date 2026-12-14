import asyncio
import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import h11
import pytest
from app import database as db
from app.core import config
from app.core.room import Rule
from app.services import engine, mini, mini_server


def signed(uid, age=0):
    data = dict(auth_date=str(int(time.time()) - age), query_id='q', user=json.dumps(dict(id=uid)))
    message = '\n'.join(f'{key}={data[key]}' for key in sorted(data))
    key = hmac.new(b'WebAppData', config.TOKEN.encode(), hashlib.sha256).digest()
    data['hash'] = hmac.new(key, message.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


def create(kind, n):
    for i in range(1, n + 1):
        db.register(str(i), 'Player ' + str(i), 'en')
    request = dict(op='create', game=kind, players=n, mode='online', request='a'*32)
    room = mini.dispatch('1', request)
    assert mini.dispatch('1', request)['key'] == room['key']
    for i in range(2, n + 1):
        room = mini.dispatch(str(i), dict(op='join', key=room['key']))
    return room


def send(uid, room, op, **options):
    return mini.dispatch(uid, dict(op=op, rev=room['rev'], key=room['key'], **options))


def test_signed_http():
    assert mini.authenticate(signed(123)) == '123'
    assert not mini.authenticate(signed(123, 22000))
    assert not mini.authenticate(signed(123).replace('123', '456'))
    assert not mini.authenticate(signed(123) + '&user=x')

    async def request(method, path, auth):
        reader = asyncio.StreamReader()
        body = b'{"op":"home"}'
        headers = [("Host", "localhost"), ("Content-Type", "application/json"),
                   ("Content-Length", str(len(body))), ("X-Telegram-Init-Data", auth)]
        client = h11.Connection(h11.CLIENT)
        reader.feed_data(client.send(h11.Request(method=method, target=path, headers=headers)))
        reader.feed_data(client.send(h11.Data(data=body)))
        reader.feed_data(client.send(h11.EndOfMessage()))
        return await mini_server.receive(h11.Connection(h11.SERVER), reader)

    assert asyncio.run(request('POST', '/api/room', 'invalid'))[0] == 401
    assert asyncio.run(request('POST', '/api/room', signed(123)))[0] == 200
    assert asyncio.run(request('GET', '/.env', ''))[0] == 404
    assert asyncio.run(request('GET', '/room.js', ''))[0] == 200


def test_private_room():
    room = create('rps', 2)
    db.register('3', 'Outsider', 'en')
    assert send('3', room, 'state')['gone']
    with pytest.raises(Rule):
        send('2', room, 'start')
    active = send('1', room, 'start')
    first = send('1', active, 'move', row=0, col=0)
    assert first['submitted'] and not first['rows']
    assert 'box' not in first
    with pytest.raises(Rule):
        send('1', active, 'move', row=0, col=1)
    end = send('2', active, 'move', row=0, col=1)
    assert end['phase'] == 'finished' and end['winners'] == ['Player 2']
    assert send('1', room, 'state')['result'] == end['result']
    assert send('1', end, 'again')['ready']
    assert send('2', end, 'again')['phase'] == 'play'
    assert db.stats('2')[0] == 3
    with pytest.raises(Rule):
        send('1', end, 'close')
    group = engine.create('rps', 2, 'live', '1', 'A', 'fa', -123)
    db.save(group)
    assert mini.dispatch('1', dict(op='join', key=group.key))['gone']
    assert len(mini.dispatch('1', dict(op='home'))['rooms']) == 1


def test_sketch_and_roles():
    room = send('1', create('fake', 3), 'start')
    assert room['draw']
    with pytest.raises(Rule):
        send('2', room, 'draw', points=[0, 0, 100, 100])
    with pytest.raises(Rule):
        send('1', room, 'draw', points=[0, 0, -1, 200])
    after = send('1', room, 'draw', points=[0, 0, 100, 100])
    assert not after['draw']
    assert send('2', room, 'state')['lines'] == [[0, 0, 100, 100]]
    r = db.load(room['key'])
    assert r.state['word'] not in send(r.state['fake'], room, 'state')['secret']
    assert send('3', after, 'chat', arg='hi')['chat'] == [['Player 3', 'hi']]
    assert 'state' not in after


def test_guess():
    room = send('1', create('number', 2), 'start')
    assert 'target' not in room and room['input'] == 'number'
    assert send('2', room, 'state')['input'] is None
    target = str(db.load(room['key']).state['target'])
    with pytest.raises(Rule):
        send('2', room, 'submit', arg=target)
    assert send('1', room, 'submit', arg=target)['phase'] == 'finished'


def test_account_and_ranks():
    uid = '31415926'
    assert not mini.dispatch(uid, {'op': 'profile'})['profile']['name']
    data = dict(op='save_profile', name='  آوا  ', lang='fa', avatar='quiz')
    player = mini.dispatch(uid, data)['profile']
    assert player['name'] == 'آوا' and player['avatar'] == 'quiz'
    for invalid in [dict(name=' '), dict(name='a'*25), dict(avatar=[]), dict(lang='xx')]:
        with pytest.raises(Rule):
            mini.dispatch(uid, {**data, **invalid})
    for chat in (-45, 0):
        r = engine.create('rps', 2, 'live', uid, 'آوا', 'fa', chat)
        engine.join(r, '2', 'B')
        r.finish([uid], 'final')
        db.save(r)
    player = mini.dispatch(uid, dict(op='profile'))['profile']
    assert player['points'] == 6 and player['best'] == 2
    assert [g['in_group'] for g in player['recent']] == [0, 1]
    for days in (7, 30):
        ranks = mini.dispatch(uid, dict(op='ranking', days=days))['ranking']
        assert ranks[0]['me'] and ranks[0]['name'] == 'آوا'
        assert uid not in json.dumps(ranks)
    with pytest.raises(Rule):
        mini.dispatch(uid, dict(op='ranking', days=42))


def test_legacy_private_rooms_reopen():
    r = engine.create('quiz', 1, 'live', '10', 'A', 'fa')
    db.register('10', 'A', 'fa')
    db.save(r)
    with db.db() as conn:
        conn.execute('DELETE FROM upgrades WHERE version=4')
    db.init()
    db.init()
    assert mini.dispatch('10', dict(op='home'))['rooms'][0]['key'] == r.key
    assert send('10', dict(key=r.key, rev=r.revision), 'start')['phase'] == 'play'
