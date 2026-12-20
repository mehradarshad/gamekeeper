# GameKeeper 4.0

[راهنمای فارسی](README_FA.md)

A bilingual Telegram party game host for 1–20 players. Friends can play in a private Mini App room or use a shared card inside a Telegram group. Both use the same Python game engine and SQLite score history.

[**Download the 42-second animated walkthrough (MP4)**](https://github.com/mehradarshad/mehradarshad/releases/download/portfolio-demos-v1/gamekeeper-walkthrough.mp4)

This illustrated three-player round shows how the shared canvas and private roles work in Fake Artist. It uses simulated data.

![Four games and their supported player counts](docs/cover.png)

## Try a round of Fake Artist

Three friends join a Mini App room. Each player takes a turn adding a stroke to the same canvas. One player has to blend in without seeing the prompt. The server builds a separate view for each participant. The [room tests](tests/test_mini.py) check both turn order and what the fake artist can see.

## Playing

- **Mini App** — Open GameKeeper from the bot menu. Choose a nickname, player icon and language. Create a room or enter a six-character invite code. Roles, guesses, voting, chat, shared drawing and rematches run inside the room. The profile shows achievements, win streaks and the ten most recent ranked outcomes.
- **Groups** — Use /play in the group. Join, manage the lobby, play, replay and see the group leaderboard there. Games with hidden roles use personal Telegram messages for confidential actions. /rooms restores a group card. /rank shows the last 7 or 30 days.
- **Party games** — Spy, Mafia, Whose Secret, Fake Artist, Charades, Two Truths and a Lie, Categories, Truth or Dare, Who Am I and Forbidden Word.
- **Quick games** — Rock Paper Scissors, Tic-tac-toe, Guess the Number and Trivia. Solo trivia is unranked.

Remote acting uses an external video call. Drawing in the Mini App uses a shared canvas. Groups can draw on paper or share a drawing.

## Run from the terminal

Use Python 3.11 or newer. In a fresh checkout, create the environment and copy the settings template.

```sh
python3 -m venv venv
venv/bin/python -m pip install -r requirements.txt
cp -n .env.example .env
```

Set `BOT_TOKEN` in the local `.env`. For temporary hosting, install `cloudflared` first. The default `MINI_APP_URL=quick` creates a public HTTPS tunnel to the Mini App. For a permanent origin, follow [Hosting](#hosting). Start one process with `venv/bin/python main.py` and open `/start` in a private chat with your bot.

## Run on macOS

Use Python 3.11 or newer. For a fresh install, enter your own Telegram bot token with SetToken.command. StartMiniApp.command and Start.command run the same application. Launch one instance and stop with Control+C. A first launch creates a virtual environment and installs dependencies. Temporary HTTPS mode uses cloudflared and installs it through Homebrew when missing.

For an existing installation, keep your private .env and database in place and restart. In temporary mode the URL changes at each restart. The bot updates its GameKeeper menu at startup. Use /start for a fresh launch button. The menu and the signed inline button open the app directly.

## Hosting

For a fixed address set MINI_APP_URL to an HTTPS origin you control. Proxy the origin to 127.0.0.1:8787 on the bot host. Override the loopback port with MINI_APP_PORT. Forward POST /api/room and X-Telegram-Init-Data. Serve the app and API on the same origin. The public file list consists of index.html, app.js, catalog.js and room.js. Keep the token and database private. Deployment details are in [operations](docs/operations.md).

## Development

- app/games contains 14 games. app/services/engine.py validates moves, membership and turn changes. app/services/mini.py builds each player's private view.
- app/handlers handles Telegram updates. app/services/delivery.py updates cards and schedules timeouts. app/database persists outcomes and upgrades earlier databases.
- web contains the Mini App. After editing locales regenerate the catalog with python3 -m web.generate. assets/words contains the bilingual game content.

Use Python 3.11+ and Node.js 22+ for the offline tests. They use a temporary database and simulated Telegram requests. The web checks use Node built-ins and require no npm packages.

```sh
python3 -m venv venv
venv/bin/python -m pip install -r requirements-dev.txt
venv/bin/python -m pytest -q
node tests/check-web.cjs
```

[Telegram Mini Apps](https://core.telegram.org/bots/webapps) · [Telegram Bot API](https://core.telegram.org/bots/api)
