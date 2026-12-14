#!/bin/zsh
set -e
cd "$(dirname "$0")"
if [ ! -x venv/bin/python ]; then
    python3 -m venv venv
    venv/bin/python -m pip install -r requirements.txt
fi
if ! venv/bin/python -B -c 'from app.core.config import TOKEN; raise SystemExit(0 if TOKEN else 1)'; then
    /bin/zsh ./SetToken.command
fi
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
if venv/bin/python -B -c 'from app.core.config import env; raise SystemExit(0 if env.get("MINI_APP_URL", "").strip() in ("", "quick") else 1)'; then
    if ! command -v cloudflared >/dev/null; then
        echo "Installing cloudflared for GameKeeper's temporary HTTPS address..."
        brew install cloudflared
    fi
    echo "Temporary Cloudflare URL for this session. Stop with Control+C."
fi
exec venv/bin/python main.py
