#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
"${PYTHON:-python3}" -B scripts/check_repo.py
git diff --cached --check
git diff --check
node --check app/app.js
node --check web/site.js
node --check web/benchmark.js
./tests.sh
