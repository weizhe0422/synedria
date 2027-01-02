# Community Edition acceptance

The current series is a prerelease. For each tag, run `./scripts/check.sh` and `./scripts/test_install.sh` from a clean checkout with Python 3.11–3.13, Node, cryptography and discord.py 2.7.1. Inspect macOS, Ubuntu and container jobs on [Actions](https://github.com/weizhe0422/synedria/actions). A cancelled job is inconclusive.

## Beta 7 · reproducible fault cases

- Revoke a queued strategy before calls. Block without charging, reject recovery and allow owner closure with a fresh revision. Reject stale confirmations, other identities, active jobs and duplicates.
- Simulate a provider timeout. Keep the attempt and diagnostic category. Preserve the partial transcript when closing. Never infer delivery or fee status from a timeout.
- Reject outstanding jobs and pending notifications at snapshot and restore. Inject failed rehearsals and preserve the last good snapshot. Release the chair lock before restoring the private copy.
- Report usage coverage and a single human assessment per completed strategy comparison. Record competing changes. These are observations with selection bias.
- Keep real API billing, Discord delivery, Mac-to-Mac cutover, longitudinal results and 72-hour availability as separate field checks.

## Historical notes

# 2.4.0 release checks

Run ./scripts/check.sh and ./scripts/test_install.sh from a committed checkout. Include cryptography for encrypted snapshot and Discord tests. Use the Actions run for the exact commit to check macOS, Ubuntu and Docker status.

The offline suite covers multi-source selection, out-of-bounds citations, batch rollback, decision flags, private search, mock blind grading and snapshot tamper rejection. An isolated Linux rehearsal upgraded a disposable Schema 5 workspace, sealed and unsealed its snapshot and restored it to an empty directory. No SLA, model ranking, Apple hardware soak or external security certification is claimed.

For deployment, stop the old service, save a verified snapshot, restore in an isolated workspace, compare project digest and roster, then run demo before enabling real work. Keep the old host offline. Monitor disk space, backup age, stuck jobs and duplicate notifications for 24–72 hours. Do not restore over newer work.

# 2.0.0 local checks

Linux x86-64, Python 3.12.16 and 3.13.5. The earlier Kairos build passed 118 tests, including launcher isolation checks. Includes the existing regression suite and new local HTTP, workspace, restore, mock chat, plugin and approval cases. No real model calls. Before repository reorganization, the browser smoke test used Qt WebEngine with disposable data for login, preview, confirmation, new agent, memory candidate and snapshot. A prior synthetic 1.0.1 vault was restored into a clean directory. No user database was used.

Reproduce with ./tests.sh and node --check app/app.js. Optional Discord tests require cryptography. See docs/MIGRATION.md before using a real snapshot.

Unverified here: Docker daemon, GitHub-hosted CI, Apple Silicon, external providers, public webhooks, external OpenAB instance, 24-hour availability and independent security review.

## Synedria setup

The Linux Python 3.12 test run passed 124 tests. A pseudo-terminal exercise changed seat order and selected roundtable mode, then started the demo on a custom port. Qt WebEngine displayed the saved identity, project, order and discussion mode. The demo smoke test exercised preview, submission, agent creation, memory candidacy and a manual snapshot. No live providers were called. The console illustration renders an ANSI session with a dark terminal palette. Actual fonts and colors depend on the terminal.
