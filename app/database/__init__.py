"""One writer. Match outcome and room transition share a transaction."""
import json, sqlite3, time
from contextlib import contextmanager
from dataclasses import asdict
from app.core import config
from app.core.room import Room

@contextmanager
def db():
    conn = sqlite3.connect(config.DB, timeout=5)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute('PRAGMA secure_delete=ON')
        with conn:
            yield conn
    finally:
        conn.close()

def init():
    config.DB.parent.mkdir(parents=True, exist_ok=True)
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS user_profiles(user_id INTEGER PRIMARY KEY,display_name TEXT,lang TEXT);
        CREATE TABLE IF NOT EXISTS group_settings(chat_id INTEGER PRIMARY KEY,lang TEXT,added_by INTEGER);
        CREATE TABLE IF NOT EXISTS rooms(code TEXT PRIMARY KEY,body TEXT NOT NULL,updated INTEGER);
        CREATE TABLE IF NOT EXISTS cards(code TEXT,chat INTEGER,msg INTEGER,PRIMARY KEY(code,chat));
        CREATE TABLE IF NOT EXISTS scores(match TEXT,uid TEXT,chat INTEGER,kind TEXT,points INTEGER,outcome TEXT,at INTEGER,PRIMARY KEY(match,uid));
        CREATE INDEX IF NOT EXISTS score_lookup ON scores(chat,at);
        CREATE INDEX IF NOT EXISTS score_profile ON scores(uid,at);
        CREATE TABLE IF NOT EXISTS upgrades(version INTEGER PRIMARY KEY);
        """)
        columns = {r[1] for r in c.execute('pragma table_info(user_profiles)')}
        if 'lang' not in columns:
            c.execute('ALTER TABLE user_profiles ADD COLUMN lang TEXT')
        if 'avatar' not in columns:
            c.execute("ALTER TABLE user_profiles ADD COLUMN avatar TEXT DEFAULT 'spy'")
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='games'").fetchone() and (not c.execute('select 1 from upgrades where version=3').fetchone()):
            from .upgrade import migrate
            migrate(c)
            c.execute('INSERT INTO upgrades VALUES (3)')
        # Existing private rooms can be resumed with their original code.
        if not c.execute('SELECT 1 FROM upgrades WHERE version=4').fetchone():
            c.execute("""UPDATE rooms SET body=json_set(body,'$.mini','legacy-' || code)
                         WHERE json_extract(body,'$.chat')=0
                         AND COALESCE(json_extract(body,'$.mini'),'')=''""")
            c.execute('INSERT INTO upgrades VALUES (4)')
    config.DB.chmod(0o600)

def profile(uid):
    with db() as c:
        row = c.execute('SELECT display_name,lang FROM user_profiles WHERE user_id=?', (uid,)).fetchone()
        return tuple(row) if row else ('', None)

def register(uid, name, lang, avatar=None):
    with db() as c:
        c.execute('INSERT INTO user_profiles(user_id,display_name,lang) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET display_name=excluded.display_name,lang=excluded.lang', (uid, name, lang))
        if avatar is not None:
            c.execute('UPDATE user_profiles SET avatar=? WHERE user_id=?', (avatar, uid))


def player_summary(uid):
    points, (wins, losses, draws), best, streak = stats(uid)
    with db() as c:
        row = c.execute('SELECT display_name,lang,avatar FROM user_profiles WHERE user_id=?', (uid,)).fetchone()
        recent = c.execute("""SELECT kind AS game, points, outcome, at, chat<>0 AS in_group
                              FROM scores WHERE uid=? ORDER BY at DESC, rowid DESC LIMIT 10""", (uid,))
        return dict(name=row[0] if row else '', lang=row[1] if row else None,
                    avatar=row[2] if row else 'spy', points=points, wins=wins, losses=losses,
                    draws=draws, best=best, streak=streak, recent=[dict(item) for item in recent])


def group(chat, lang=None):
    with db() as c:
        if lang:
            c.execute('INSERT INTO group_settings(chat_id,lang) VALUES(?,?) ON CONFLICT(chat_id) DO UPDATE SET lang=excluded.lang', (chat, lang))
        row = c.execute('SELECT lang FROM group_settings WHERE chat_id=?', (chat,)).fetchone()
        return row[0] if row else 'fa'

def write(c, r):
    body = asdict(r)
    if r.kind in ('raaz', 'truths') and r.phase == 'finished':
        body['result'] = r.tr('پایان دست · متن خصوصی ذخیره نشد.', 'Complete · private text not retained.')
    c.execute('INSERT OR REPLACE INTO rooms VALUES(?,?,?)', (r.key, json.dumps(body, ensure_ascii=False), r.touched))

def save(r):
    r.touched = int(time.time())
    with db() as c:
        write(c, r)
        if r.phase == 'finished' and r.ranked:
            for u in r.players:
                win = u in r.winners
                pts, out = (3, 'W') if win else (1, 'D') if not r.winners else (0, 'L')
                c.execute('INSERT OR IGNORE INTO scores VALUES(?,?,?,?,?,?,?)', (r.match, u, r.chat, r.kind, pts, out, r.touched))

def load(key):
    with db() as c:
        row = c.execute('SELECT body FROM rooms WHERE code=?', (key,)).fetchone()
        return Room(**json.loads(row[0])) if row else None

def rooms():
    with db() as c:
        return [Room(**json.loads(x[0])) for x in c.execute('SELECT body FROM rooms ORDER BY updated DESC,rowid DESC')]

def cleanup(now):
    with db() as c:
        c.execute("DELETE FROM rooms WHERE updated<=? AND json_extract(body,'$.phase') IN ('closed','finished')", (now - 86400,))
        c.execute('DELETE FROM cards WHERE substr(code,1,6) NOT IN (SELECT code FROM rooms)')

def card(key, chat, msg=None):
    with db() as c:
        if msg is not None:
            c.execute('INSERT OR REPLACE INTO cards VALUES(?,?,?)', (key, chat, msg))
        row = c.execute('SELECT msg FROM cards WHERE code=? AND chat=?', (key, chat)).fetchone()
        return row[0] if row else None

def ranking(chat, days, viewer=None):
    with db() as c:
        table = c.execute("""
            WITH ranked AS (
                SELECT uid, SUM(points) AS points, COUNT(*) AS games,
                       ROW_NUMBER() OVER (ORDER BY SUM(points) DESC, COUNT(*), uid) AS place
                FROM scores WHERE (?=0 OR chat=?) AND at>=? GROUP BY uid
            )
            SELECT COALESCE(NULLIF(p.display_name,''),'👤') AS name, points, games,
                   place, uid=? AS me, p.avatar
            FROM ranked LEFT JOIN user_profiles p ON p.user_id=ranked.uid
            WHERE place<=10 OR uid=? ORDER BY place
        """, (chat, chat, time.time() - days * 86400, viewer, viewer)).fetchall()
        if viewer is not None:
            return [dict(row) for row in table]
        return [tuple(row[:3]) for row in table]


def stats(uid):
    with db() as c:
        rows = c.execute('SELECT points,outcome FROM scores WHERE uid=? ORDER BY rowid', (uid,)).fetchall()
    best = streak = 0
    for _, out in rows:
        streak = streak + 1 if out == 'W' else 0
        best = max(streak, best)
    return (sum((x[0] for x in rows)), [sum((x[1] == v for x in rows)) for v in 'WLD'], best, streak)
