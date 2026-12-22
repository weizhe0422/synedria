#!/bin/sh
set -eu
cd "$(dirname "$0")"
scratch=$(mktemp -d)
HOME=$scratch
export HOME
unset SYNEDRIA_HOME KAIROS_HOME KAIROS_CONTAINER
export PYTHONPATH="$PWD/app" PYTHONNOUSERSITE=1
trap 'rm -rf "$scratch"' EXIT
"${PYTHON:-python3}" -B -m unittest discover -s tests -b -q
