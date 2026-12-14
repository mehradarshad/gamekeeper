"""One-time migration on a copy of the previous database."""
import json
from app.core.room import Room
from . import write

def migrate(c):
    for g in c.execute("SELECT * FROM games WHERE status NOT IN ('cancelled','finished','spy_finished')"):
        key = g['code']
        names = {str(x[0]): x[1] for x in c.execute('SELECT user_id,name FROM players WHERE game_code=? ORDER BY rowid', (key,))}
        host = str(g['host_id'])
        chat = g['origin_chat_id'] or 0
        pref = c.execute('SELECT lang FROM group_settings WHERE chat_id=?' if chat else 'SELECT lang FROM user_profiles WHERE user_id=?', (chat or host,)).fetchone()
        kind = g['game_type']
        r = Room(key, kind, host, chat, (pref[0] if pref else None) or 'fa', 'online', names, 2 if kind in ('xo', 'rps') else 10)
        state = c.execute('SELECT payload FROM extra_game_state WHERE game_code=?', (key,)).fetchone()
        if g['status'] != 'lobby':
            r.notice = r.tr('نسخه جدید؛ میزبان دوباره شروع کند.', 'Updated. Host, restart the round.')
            if state and kind in ('charades', 'number', 'rps', 'xo'):
                s = json.loads(state[0])
                if kind == 'charades':
                    r.state = {'actor': str(s['actor_id']), 'word': s['word'], 'used': s.get('used', [s['word']])}
                if kind == 'number':
                    r.state = {'turn': str(s['turn_order'][s['turn_index']]), 'target': s['target'], 'low': s['min'], 'high': s['max'], 'count': s['attempts']}
                if kind == 'rps':
                    r.state = {'box': s.get('moves', {})}
                if kind == 'xo':
                    r.state = {'turn': str(s['turn_id']), 'board': [x or '▫️' for x in s['board']]}
                r.step('play')
        write(c, r)
    c.execute('UPDATE players SET secret=NULL')
    c.execute('DELETE FROM extra_game_state')
    c.execute('UPDATE games SET spy_common_word=NULL,spy_spy_word=NULL,spy_id=NULL')
    for table in ('guesses', 'rounds', 'spy_votes', 'spy_ready'):
        c.execute('DELETE FROM ' + table)
