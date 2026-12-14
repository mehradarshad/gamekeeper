"""Run python -m web.generate from the project root after catalog updates."""
import json
from pathlib import Path
from app.games.catalog import COPY, GAMES
games = [dict(k=k, low=g.low, high=g.high, fa=COPY['fa'][k], en=COPY['en'][k]) for k, g in GAMES.items()]
Path(__file__).with_name('catalog.js').write_text('const catalog = ' + json.dumps(games, ensure_ascii=False, indent=2) + ';\n')
