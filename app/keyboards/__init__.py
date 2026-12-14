from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from app.games.catalog import GAMES, guide, title, options
import time

def kb(rows):
    if not rows:
        return None
    return InlineKeyboardMarkup([[InlineKeyboardButton(t, url=a) if a.startswith('https://') else InlineKeyboardButton(t, callback_data=a) for t, a in row] for row in rows])

def setup(lang, cat='all', mode='', n=0):

    def tr(a, b):
        return b if lang == 'en' else a
    if not mode:
        return (tr('چطور بازی می‌کنید؟', 'How are you playing?'), kb([[(tr('🤝 حضوری', '🤝 Together'), f'm|{cat}|live'), (tr('🌐 آنلاین', '🌐 Online'), f'm|{cat}|online')]]))
    if not n:
        nums = [(str(i), f'n|{cat}|{mode}|{i}') for i in range(1, 21) if options(i, cat)]
        return (tr('چند نفرید؟', 'How many players?'), kb([nums[i:i + 5] for i in range(0, len(nums), 5)] + [[('↩', f'm|{cat}')]]))
    games = options(n, cat)
    rows = []
    for k in games:
        g = GAMES[k]
        badge = {'charades': '📹 ', 'fake': '🖌 ', 'dare': '🎙 ', 'spy': '💬 ', 'mafia': '💬 ', 'taboo': '💬 ', 'who': '💬 '}.get(k, '') if mode == 'online' else ''
        label = f'{title(k, lang)}  ·  {g.low}–{g.high}  {badge}'
        rows.append([(label, f'pick|{cat}|{mode}|{n}|{k}')])
    rows += [[(tr('🎲 تصادفی', '🎲 Random'), f'pick|{cat}|{mode}|{n}|random')], [('↩', f'm|{cat}|{mode}')]]
    return (('🤝' if mode == 'live' else '🌐') + f'  {n} 👤', kb(rows))

def room_key(r, op, arg=''):
    return f'r|{r.key}|{r.revision}|{op}|{arg}'

def controls(r, u=None, secret=False, username=''):
    tr = r.tr

    def key(op, arg=''):
        return room_key(r, op, arg)
    g = GAMES[r.kind]
    head = title(r.kind, r.lang) + '  ·  ' + ('🤝' if r.mode == 'live' else '🌐') + f'  {len(r.ids)}/{r.seats}'
    head += '  ·  ' + r.key
    needs_dm = bool(r.chat and username and hasattr(g.module, 'private'))
    if needs_dm and r.phase == 'lobby':
        head += '\n' + tr('برای دریافت نقش و پیام خصوصی، ربات را فعال کنید.', 'Enable private messages before playing.')
    head += '\n👑 ' + r.players.get(r.host, '—')
    if r.seconds:
        head += f'   ⏱ {r.seconds}s'
    if r.deadline:
        head += tr(' · پایان به وقت تهران ', ' · Ends UTC ') + time.strftime('%H:%M:%S', time.gmtime(r.deadline + (12600 if r.lang == 'fa' else 0)))
    if secret:
        fn = getattr(g.module, 'private', None)
        if not fn or not r.active:
            return None
        text, rows = fn(r, u)
        if not text:
            return None
        if u in r.state.get('box', {}) and r.phase not in ('review', 'day'):
            if r.kind in ('raaz', 'names') or r.phase == 'vote':
                text = tr('پاسخ ثبت شد.', 'Saved.')
            rows = []
            text += ' ✅'
        return ('🔒 ' + title(r.kind, r.lang) + ' · ' + r.key + '\n' + text, kb([[(t, key('dm', a)) for t, a in row] for row in rows]))
    rows = []
    if r.phase == 'lobby':
        body = guide(r.kind, r.lang, r.mode) + '\n\n' + r.names(r.ids)
        if len(r.ids) < r.seats:
            rows.append([(tr('ورود به بازی', 'Join'), key('join'))])
        if needs_dm:
            rows.append([(tr('فعال‌سازی پیام خصوصی', 'Enable private messages'), f'https://t.me/{username}?start=setup')])
        rows.append([(tr('▶️ شروع', '▶️ Start'), key('start'))])
    elif r.phase == 'closed':
        body = tr('روم بسته شد.', 'Closed.')
    elif r.phase == 'finished':
        body = r.result + '\n' + ('🏆 ' + r.names(r.winners) if r.winners else tr('پایان دست', 'Round over'))
        rows = [[(tr('دوباره', 'Rematch') + f' {len(r.replay)}/{len(r.ids)}', key('again'))]]
    else:
        body, buttons = g.module.view(r, u)
        rows = [[(t, key('move', a)) for t, a in row] for row in buttons]
        if needs_dm and any(g.module.private(r, i)[0] for i in r.ids):
            body += '\n' + tr('📩 پیام خصوصی ربات را ببینید.', '📩 Check your DM.')
    if r.active and r.mode == 'live' and (r.kind in ('spy', 'fake', 'charades', 'mafia', 'dare', 'taboo', 'who')):
        body += '\n' + tr('🤝 اجرا و گفتگو حضوری', '🤝 Play and discuss in person')
    if r.phase != 'closed':
        rows.append([(tr('⚙️ مدیریت', '⚙ Manage'), key('manage')), (tr('خروج', 'Leave'), key('askleave'))])
    return (head + '\n\n' + body + ('\n' + r.notice if r.notice else ''), kb(rows))

def panel(r):

    def key(op, arg=''):
        return room_key(r, op, arg)
    tr = r.tr
    rows = [[(str(t) + 's' if t else tr('خاموش', 'Off'), key('timer', str(t))) for t in (0, 30, 60, 120, 300)]]
    for i in r.ids:
        if i != r.host:
            rows.append([('👑 ' + r.players[i], key('host', i)), ('🚪 ' + r.players[i], key('askkick', i))])
    if r.active:
        rows.append([(tr('🔔 یادآوری نوبت', '🔔 Remind players'), key('remind'))])
    if r.phase == 'lobby':
        choices = [(title(k, r.lang), key('switch', k)) for k, g in GAMES.items() if g.high >= len(r.ids) and k != r.kind]
        rows.extend((choices[i:i + 2] for i in range(0, len(choices), 2)))
    else:
        rows.append([(tr('بازگشت به لابی', 'Reset to lobby'), key('askback'))])
    rows.append([(tr('بستن روم', 'Close'), key('askclose'))])
    return (tr('زمان هر نوبت یا مرحله · 👑 انتقال میزبانی · 🚪 حذف بازیکن', 'Turn or phase timer · 👑 Transfer host · 🚪 Remove player'), kb(rows))
