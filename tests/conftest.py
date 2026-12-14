import os
os.environ['BOT_TOKEN'] = '123456:offline_fixture'
os.environ['MINI_APP_URL'] = 'https://game.example'
import pytest
from app import database as db
from app.core import config

@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(config, 'DB', tmp_path / 'tmp.sqlite3')
    db.init()
