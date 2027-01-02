#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
"${PYTHON:-python3}" -B scripts/check_repo.py
git diff --cached --check
git diff --check
node --check app/app.js
node --check app/locale.js
node --check web/site.js
node --check web/benchmark.js
node scripts/check_benchmark.js
if [ "${GITHUB_ACTIONS:-}" = true ]; then
    python3 -m pip install --disable-pip-version-check "discord.py==2.7.1"
    python3 -c "import discord"
fi
./tests.sh
