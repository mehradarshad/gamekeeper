#!/bin/zsh
set -e
cd "$(dirname "$0")"
umask 077
exec python3 -m app.core.token_setup
