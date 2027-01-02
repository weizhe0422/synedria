#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
export HOME="$sandbox/new home"
unset KAIROS_HOME SYNEDRIA_HOME
python3 scripts/build_site.py "$sandbox/site"
if [ -f docs/Synedria-CE-1.0.0-beta.7.zip ] || [ "${GITHUB_ACTIONS:-}" = true ]; then
  python3 scripts/check_upgrade.py "$sandbox/site/install.sh"
fi
cd "$sandbox/site"
sh -n install.sh
sh install.sh > "$sandbox/log"
bin="$HOME/.local/bin/synedria"
test "$("$bin" --version)" = "1.0.0-rc.1"
grep -Fq 'Synedria Community Edition v1.0.0-rc.1' "$sandbox/log"
grep -Fq 'CE v1.0.0-rc.1' "$OLDPWD/app/studio.html"
grep -Fq 'Synedria-CE-1.0.0-rc.1.zip' index.html
test -s screens-v4.json
printf 'Nova\nReview\n2,1\n1\n18917\n1\ny\n' | "$bin" setup > "$sandbox/log"
"$bin" acceptance | grep "REHEARSAL PASS"
original=$("$bin" token)
sh install.sh > "$sandbox/log"
test "$original" = "$("$bin" token)"
"$bin" status | grep 'Assistant Nova'
sed "s/^DIGEST = .*/DIGEST = 'invalid'/" install.sh > broken.sh
if sh broken.sh > "$sandbox/log" 2>&1; then exit 1; fi
grep 'damaged download' "$sandbox/log"
echo personal > "$bin"
if sh install.sh > "$sandbox/log" 2>&1; then exit 1; fi
grep -q 'Existing command preserved' "$sandbox/log"
grep -q personal "$bin"
echo 'INSTALL PASS'
