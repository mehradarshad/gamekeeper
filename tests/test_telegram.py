"""Offline Bot API simulation exercising actual PTB updates and dispatcher."""
from itertools import count
import asyncio, json, httpx
from telegram import Update
from telegram.request import HTTPXRequest
import main
from app import database as db

def test_telegram(monkeypatch):
    bot = {'id': 123456, 'first_name': 'GameKeeper', 'username': 'TestKeeperBot', 'is_bot': True}
    serial = count(1)
    sent = []
    errors = []

    def api(req):
        method = req.url.path.split('/')[-1]
        from urllib.parse import parse_qs
        data = {k: v[0] for k, v in parse_qs(req.content.decode()).items()}
        sent.append((method, data))
        result = True
        if method == 'getMe':
            result = bot
        if method == 'sendMessage':
            chat = int(data['chat_id'])
            result = {'message_id': next(serial), 'date': 10, 'chat': {'id': chat, 'type': 'private' if chat > 0 else 'group'}, 'from': bot, 'text': data['text']}
        return httpx.Response(200, json=dict(ok=True, result=result))

    def request():
        return HTTPXRequest(httpx_kwargs={'transport': httpx.MockTransport(api)})

    async def report(update, context):
        errors.append(context.error)
    from telegram.ext import ApplicationBuilder
    monkeypatch.setattr(main, 'ApplicationBuilder', lambda: ApplicationBuilder().request(request()).get_updates_request(request()))
    monkeypatch.setattr(main, 'error', report)
    app = main.build()

    async def push(u, text, chat=None, button=False):
        usr = {'id': u, 'first_name': 'player' + str(u), 'is_bot': False}
        message = {'message_id': next(serial), 'date': 10, 'from': usr, 'chat': {'id': chat or u, 'type': 'group' if chat else 'private'}, 'text': text}
        if button:
            message.update({'from': bot, 'text': 'card'})
            data = {'callback_query': {'id': str(next(serial)), 'from': usr, 'chat_instance': 'fixture', 'message': message, 'data': text}}
        else:
            data = {'message': message}
        await app.process_update(Update.de_json(dict(update_id=next(serial), **data), app.bot))
        assert not errors, errors

    def choose(prefix):
        for _, d in reversed(sent):
            markup = json.loads(d.get('reply_markup', '{}'))
            for row in markup.get('inline_keyboard', []):
                for b in row:
                    if b.get('callback_data', '').startswith(prefix):
                        return b['callback_data']
        raise AssertionError(prefix)

    async def scenario():
        async with app:
            app.bot_data['mini_url'] = 'https://game.example'
            await push(10, '/start')
            launch = json.loads(sent[-1][1]['reply_markup'])['inline_keyboard'][0][0]
            assert launch['web_app']['url'] == 'https://game.example?play=1&lang=fa'
            before = len(sent)
            for message in ('/play', '/rooms', '/help', '/profile', '/rank', 'hello', '42'):
                await push(10, message)
            assert len(sent) == before
            await push(10, '/play', -55)
            for prefix in ('m|all|live', 'n|all|live|2', 'pick|all|live|2|number', 'create|'):
                await push(10, choose(prefix), -55, True)
            r = db.rooms()[0]
            key = 'r|' + r.key + '|' + r.revision + '|'
            await push(20, choose(key + 'join'), -55, True)
            assert db.profile(20) == ('player20', 'fa')
            await push(20, choose(key + 'start'), -55, True)
            assert db.load(r.key).phase == 'lobby'
            await push(10, choose(key + 'manage'), -55, True)
            assert sent[-1][1]['chat_id'] == '-55'
            await push(20, choose(key + 'timer|30'), -55, True)
            assert db.load(r.key).seconds == 0
            await push(10, choose(key + 'start'), -55, True)
            r = db.load(r.key)
            assert r.active
            await push(10, f"/number@TestKeeperBot {r.key} {r.state['target']}", -55)
            assert db.load(r.key).winners == ['10']
            await push(10, '/rank', -55)
            assert 'player10' in sent[-1][1]['text']
            assert not any(d.get('chat_id') in ('10', '20') for _, d in sent[before:])
            await push(10, '/rooms', -55)
            await push(10, '/help', -55)
            await push(10, '/play', -55)
            for prefix in ('m|all|online', 'n|all|online|3', 'pick|all|online|3|spy', 'create|'):
                await push(10, choose(prefix), -55, True)
            spy = db.rooms()[0]
            key = 'r|' + spy.key + '|' + spy.revision + '|'
            for uid in (20, 30):
                await push(uid, choose(key + 'join'), -55, True)
            await push(10, choose(key + 'start'), -55, True)
            spy = db.load(spy.key)
            assert spy.active and spy.chat == -55
            for uid in spy.ids:
                expected = spy.state['other'] if uid == spy.state['spy'] else spy.state['word']
                assert any(d.get('chat_id') == uid and expected in d['text'] for _, d in sent)
            assert '🔐' not in sent[-1][1]['text']
            key = 'r|' + spy.key + '|' + spy.revision + '|'
            for uid in spy.ids:
                await push(int(uid), choose(key + 'dm|ready'), button=True)
            vote = db.load(spy.key)
            assert vote.phase == 'vote'
            key = 'r|' + vote.key + '|' + vote.revision + '|'
            for i, uid in enumerate(vote.ids):
                target = vote.ids[(i+1) % len(vote.ids)]
                await push(int(uid), choose(key + 'dm|' + target), button=True)
            assert db.load(spy.key).phase == 'finished'
            assert sent[-1][1]['chat_id'] == '-55'
    asyncio.run(scenario())
