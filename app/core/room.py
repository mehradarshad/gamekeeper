from dataclasses import dataclass, field
import time, secrets, string, unicodedata
from collections import Counter

def digits(text):
    return text.translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789'))

def norm(text):
    text = digits(unicodedata.normalize('NFKC', text)).casefold().replace('ي', 'ی').replace('ك', 'ک')
    return ''.join(text.split()).replace('‌', '')

def clean(text):
    text = ''.join((c for c in text if unicodedata.category(c) != 'Cf' or c == '‌'))
    return ' '.join(digits(text).split())[:24]

def nonce():
    return secrets.token_hex(5)

def code():
    return ''.join((secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6)))

class Rule(ValueError):
    """Short, displayable response to an invalid move."""

@dataclass
class Room:
    key: str
    kind: str
    host: str
    chat: int
    lang: str
    mode: str
    players: dict
    seats: int
    phase: str = 'lobby'
    revision: str = field(default_factory=nonce)
    match: str = field(default_factory=nonce)
    seconds: int = 0
    deadline: int = 0
    state: dict = field(default_factory=dict)
    result: str = ''
    winners: list = field(default_factory=list)
    replay: list = field(default_factory=list)
    notice: str = ''
    ranked: bool = True
    touched: int = field(default_factory=lambda: int(time.time()))

    quiz_used: list = field(default_factory=list)
    mini: str = ''  # Creation receipt for Mini App rooms, empty for chat rooms.

    @property
    def ids(self):
        return list(self.players)

    @property
    def active(self):
        return self.phase not in ('lobby', 'finished', 'closed')

    def tr(self, fa, en):
        return en if self.lang == 'en' else fa

    def names(self, ids):
        return '، '.join((self.players[i] for i in ids)) or '—'

    def check(self, ok, fa='این حرکت مجاز نیست.', en='Invalid move.'):
        if not ok:
            raise Rule(self.tr(fa, en))

    def owner(self, u):
        self.check(u == self.host, 'فقط میزبان می‌تواند.', 'Host only.')

    def renew(self):
        self.revision = nonce()
        self.deadline = int(time.time()) + self.seconds if self.active and self.seconds else 0

    def step(self, phase):
        self.phase = phase
        self.notice = ''
        self.renew()

    def reset(self, notice=''):
        self.match = nonce()
        self.state = {}
        self.result = ''
        self.winners = []
        self.replay = []
        self.ranked = True
        self.step('lobby')
        self.notice = notice

    def finish(self, winners, text, ranked=True):
        self.winners = list(dict.fromkeys(winners))
        self.notice = ''
        self.result = text
        self.ranked = ranked
        self.state = {}
        self.step('finished')

    def collect(self, u, value, eligible=None):
        box = self.state.setdefault('box', {})
        self.check(u in (eligible if eligible is not None else self.players))
        self.check(u not in box, 'قبلاً ثبت شده.', 'Already submitted.')
        box[u] = value
        return len(box) == len(eligible if eligible is not None else self.players)

    def leaders(self):
        count = Counter(self.state['box'].values())
        return [i for i in count if count[i] == max(count.values())]

    def score(self, scores, text=''):
        winners = [i for i, v in scores.items() if v == max(scores.values()) and v > 0]
        self.finish(winners, text + '\n' + ' · '.join((f'{self.players[i]} {v}' for i, v in scores.items())))

    def progress(self):
        return f"  ({len(self.state.get('box', {}))}/{len(self.players)})"

    def turn(self, u):
        self.check(u == self.state['turn'], 'الان نوبت تو نیست.', 'Wait for your turn.')

    def next(self):
        self.state['turn'] = self.ids[(self.ids.index(self.state['turn']) + 1) % len(self.players)]
        self.renew()
