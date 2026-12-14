"""Private configuration. Environment variables take precedence."""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

def settings():
    file = ROOT / '.env'
    values = {}
    if file.exists():
        for line in file.read_text().splitlines():
            if '=' in line and (not line.lstrip().startswith('#')):
                k, v = line.split('=', 1)
                values[k.strip()] = v.strip().strip('"').strip("'")
    return {**values, **os.environ}
env = settings()
TOKEN = env.get('BOT_TOKEN') or env.get('TELEGRAM_BOT_TOKEN', '')
DB = ROOT / (env.get('GAMEKEEPER_DB_PATH') or env.get('DATABASE_PATH') or 'data/gamekeeper.sqlite3')
SUPPORT = env.get('SUPPORT_USERNAME', '').lstrip('@')
