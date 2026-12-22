# Contributing

Use a fresh data directory and synthetic data. Use Python 3.11+, Git and Node.js. Run `./scripts/check.sh` from a Git checkout after staging the files you want to contribute. The scan checks the index. Tests use the working tree. Review both with `git status` and `git diff --cached`. For a source archive, run `./tests.sh` and `node --check app/app.js`. Describe how to reproduce the change and its effect on owner authorization, data leaving the device, retries and recovery. Include positive and refusal cases. Avoid API breaks within v2.x and do not commit credentials or model transcripts. Keep adapters optional. Submit original work you have rights to contribute under Apache-2.0.

## Layout and checks

- `app/` contains the runtime, Studio assets and bundled example profiles. Store personal profiles outside the repository.
- `tests/` holds local fixtures and regression tests. Add a failing test before fixing a regression.
- `examples/` shows the provider and client interfaces. See [API](docs/API.md).
- `scripts/check_repo.py` checks staged paths, executable bits, common credential patterns, unexpected binaries and local Markdown links. This heuristic cannot detect all confidential content or audit history. For an optional pre-commit check on a fresh clone, run `git config --local core.hooksPath .githooks` after inspecting the hook. Avoid replacing existing hooks.
- CI runs Linux and macOS tests plus a separate Compose smoke test. No provider credentials should be added to CI.

## Release checklist

Review provenance, license and name availability before making a public repository. Create a clean repository from tracked release files only. Enable private security reports. Run the GitHub workflow, container smoke test, macOS CLI checks and manual cases in REGRESSION.md. Retain the ability to revert by operating on a copy. Tag only after approval by the maintainer.
