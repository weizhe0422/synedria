# 2.0.0 local checks

Linux x86-64, Python 3.12.16 and 3.13.5. The earlier Kairos build passed 118 tests, including launcher isolation checks. Includes the existing regression suite and new local HTTP, workspace, restore, mock chat, plugin and approval cases. No real model calls. Before repository reorganization, the browser smoke test used Qt WebEngine with disposable data for login, preview, confirmation, new agent, memory candidate and snapshot. A prior synthetic 1.0.1 vault was restored into a clean directory. No user database was used.

Reproduce with ./tests.sh and node --check app/app.js. Optional Discord tests require cryptography. See docs/MIGRATION.md before using a real snapshot.

Unverified here: Docker daemon, GitHub-hosted CI, Apple Silicon, external providers, public webhooks, external OpenAB instance, 24-hour availability and independent security review.

## Synedria setup

The Linux Python 3.12 test run passed 124 tests. A pseudo-terminal exercise changed seat order and selected roundtable mode, then started the demo on a custom port. Qt WebEngine displayed the saved identity, project, order and discussion mode. The demo smoke test exercised preview, submission, agent creation, memory candidacy and a manual snapshot. No live providers were called. The console illustration renders an ANSI session with a dark terminal palette. Actual fonts and colors depend on the terminal.
