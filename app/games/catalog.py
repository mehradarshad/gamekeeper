from . import spy, raaz, fake, charades, rps, xo, number, truths, names, dare, who, taboo, mafia, quiz
from dataclasses import dataclass
import json
from app.core.config import ROOT

@dataclass(frozen=True)
class Game:
    module: object
    low: int
    high: int
    quick: bool = False
GAMES = {
    "spy": Game(spy, 3, 10, quick=False),
    "mafia": Game(mafia, 6, 15, quick=False),
    "raaz": Game(raaz, 3, 10, quick=False),
    "fake": Game(fake, 3, 10, quick=False),
    "charades": Game(charades, 2, 10, quick=False),
    "truths": Game(truths, 3, 12, quick=False),
    "names": Game(names, 2, 15, quick=False),
    "dare": Game(dare, 2, 15, quick=False),
    "who": Game(who, 3, 10, quick=False),
    "taboo": Game(taboo, 4, 12, quick=False),
    "rps": Game(rps, 2, 2, quick=True),
    "xo": Game(xo, 2, 2, quick=True),
    "number": Game(number, 2, 10, quick=True),
    "quiz": Game(quiz, 1, 20, quick=True),
}
COPY = {lang: json.loads((ROOT / 'locales' / f'{lang}.json').read_text()) for lang in ['fa', 'en']}

def options(n, category='all'):
    return [k for k, g in GAMES.items() if g.low <= n <= g.high and (category == 'all' or (category == 'quick') == g.quick)]

def title(k, lang):
    return COPY[lang][k][0]

def guide(k, lang, mode):
    row = COPY[lang][k]
    return row[1] + ' ' + row[2 if mode == 'live' else 3]
