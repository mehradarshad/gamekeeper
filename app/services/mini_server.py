"""Loopback HTTP adapter for the Mini App. Runs in the bot event loop."""
import asyncio
import json
import logging
import re
from contextlib import suppress
from urllib.parse import urlsplit

import h11
from app.core.config import ROOT, env
from app.core.room import Rule
from app.services import mini
from app.services.delivery import lock

FILES = {'/': 'index.html', '/index.html': 'index.html',
         '/app.js': 'app.js', '/catalog.js': 'catalog.js', '/room.js': 'room.js'}


async def handle(request, body):
    path = urlsplit(request.target.decode('ascii')).path
    if request.method == b'GET' and path in FILES:
        file = ROOT / 'web' / FILES[path]
        mime = 'text/html' if file.suffix == '.html' else 'application/javascript'
        return 200, mime, file.read_bytes()
    if request.method != b'POST' or path != '/api/room':
        return 404, 'text/plain', b'Not found'
    headers = dict(request.headers)
    if headers.get(b'content-type', b'').split(b';')[0] != b'application/json':
        return 415, 'text/plain', b'JSON required'
    uid = mini.authenticate(headers.get(b'x-telegram-init-data', b'').decode('ascii'))
    if not uid:
        return 401, 'application/json', b'{}'
    data = json.loads(body)
    if not isinstance(data, dict):
        return 400, 'application/json', b'{}'
    try:
        async with lock:
            result = mini.dispatch(uid, data)
    except Rule as exc:
        result = {'error': str(exc)}
    return 200, 'application/json', json.dumps(result, ensure_ascii=False).encode()


async def receive(conn, reader):
    body = bytearray()
    request = None
    while True:
        event = conn.next_event()
        if event is h11.NEED_DATA:
            chunk = await reader.read(8192)
            if not chunk:
                raise ConnectionError
            conn.receive_data(chunk)
        elif isinstance(event, h11.Request):
            request = event
        elif isinstance(event, h11.Data):
            body.extend(event.data)
            if len(body) > 8192:
                return 413, 'text/plain', b'Too large'
        elif isinstance(event, h11.EndOfMessage):
            return await handle(request, body)
        else:
            raise ConnectionError


async def serve(reader, writer):
    conn = h11.Connection(h11.SERVER)
    try:
        try:
            async with asyncio.timeout(15):
                status, mime, body = await receive(conn, reader)
        except (ValueError, RecursionError, UnicodeError):
            status, mime, body = 400, 'application/json', b'{}'
        headers = [('Content-Type', mime + '; charset=utf-8'), ('Content-Length', str(len(body))),
                   ('Cache-Control', 'no-store'), ('Connection', 'close'),
                   ('Referrer-Policy', 'no-referrer'), ('X-Content-Type-Options', 'nosniff')]
        writer.write(conn.send(h11.Response(status_code=status, headers=headers)))
        writer.write(conn.send(h11.Data(data=body)))
        writer.write(conn.send(h11.EndOfMessage()))
        await writer.drain()
    except (TimeoutError, ConnectionError, h11.ProtocolError):
        pass
    except Exception as exc:
        logging.error('Mini App request failed: %s', type(exc).__name__)
    finally:
        writer.close()


async def start(app):
    address = env.get('MINI_APP_URL', '').strip().rstrip('/')
    if not address:
        address = 'quick'
    if address != 'quick' and not re.fullmatch(r'https://[a-zA-Z0-9.-]+(:[0-9]+)?', address):
        raise SystemExit('MINI_APP_URL requires an HTTPS origin or quick.')
    port = 0 if address == 'quick' else int(env.get('MINI_APP_PORT', '8787'))
    server = await asyncio.start_server(serve, '127.0.0.1', port)
    app.bot_data['mini_server'] = server
    try:
        if address == 'quick':
            port = server.sockets[0].getsockname()[1]
            proc = await asyncio.create_subprocess_exec(
                'cloudflared', 'tunnel', '--url', f'http://127.0.0.1:{port}',
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
            app.bot_data['mini_tunnel'] = proc
            async with asyncio.timeout(50):
                async for line in proc.stdout:
                    match = re.search(rb'https://[a-z0-9-]+\.trycloudflare\.com\b', line)
                    if match:
                        address = match.group().decode()
                        break
                else:
                    raise RuntimeError('No tunnel URL')
            app.bot_data['mini_watch'] = asyncio.create_task(watch(app, proc))
        app.bot_data['mini_url'] = address
        logging.info('Mini App ready. Open /start in a private chat.')
    except (OSError, RuntimeError, TimeoutError) as exc:
        await stop(app)
        raise SystemExit('Could not start Mini App. Check cloudflared and the connection.') from exc


async def watch(app, proc):
    async for _ in proc.stdout:
        pass
    app.bot_data.pop('mini_url', None)
    logging.error('Mini App tunnel ended. Restart StartMiniApp.command.')


async def stop(app):
    app.bot_data.pop('mini_url', None)
    server = app.bot_data.pop('mini_server', None)
    if server:
        server.close()
        await server.wait_closed()
    task = app.bot_data.pop('mini_watch', None)
    if task:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
    proc = app.bot_data.pop('mini_tunnel', None)
    if proc and proc.returncode is None:
        with suppress(ProcessLookupError):
            proc.terminate()
            try:
                await asyncio.wait_for(proc.wait(), 4)
            except TimeoutError:
                proc.kill()
                await proc.wait()
