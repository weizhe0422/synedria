#!/bin/sh
set -eu
cd "$(dirname "$0")"
command -v "${PYTHON:-python3}" >/dev/null && "${PYTHON:-python3}" -c 'import sys; sys.exit(sys.version_info < (3,11))' || {
  echo 'Synedria requires Python 3.11+ / 請安裝 Python 3.11 以上版本' >&2
  exit 1
}
exec sh ./synedria setup
