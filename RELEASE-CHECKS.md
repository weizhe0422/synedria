# Community Edition acceptance

## RC1 field checks · 實機驗收

RC1 is a release candidate. Run the following with the installed executable, or replace `synedria` with `./synedria` in a source checkout.

1. **Upgrade and rollback.** Drain jobs and pending notifications. Stop writers. Save a verified snapshot and a separate private copy of the entire workspace and the old program. Keep credentials out of public backups. Save the project name and previous version. In the repository, `./scripts/test_install.sh` tests archived Beta 6 → Beta 7 → installed RC1, Schema 5 → 6 and an isolated rollback to Beta 7. The portable ZIP omits historical archives. The test never downgrades a live database.
2. **Offline.** Run `synedria --version` and `synedria acceptance`. Expect 9 recorded steps, 0 model calls and REHEARSAL PASS. This creates and deletes a disposable workspace. Simulated seat times may be zero. It makes no inference about real speed. To launch the current project in demo, use `synedria serve`. Use `synedria token` in a private terminal. Studio binds to loopback by default. Rotate a shared token with `synedria rotate`.
3. **Optional live test.** Only on a machine allowed to contact external services, run `synedria acceptance --live`. Check the printed synthetic prompt and the charge notice. Typing LIVE authorizes up to nine invocations through the default Claude, Codex, Gemini (agy) and Grok CLIs using your signed-in accounts. No private project, approved memory, web search, LINE or Discord is selected. Use a dedicated test account and check provider settings. No automatic retries. Review any provider errors before running again. Four-way overlap must be positive for both waves. It measures simultaneous worker time, which includes CLI overhead. USD and token figures are partial where coverage is incomplete. Temporary data is removed when the command exits. Save the summary locally.
4. **Mac mini transfer.** On the stopped source use `synedria snapshot`, then `synedria drill PATH`. Transfer privately, preferably using seal and unseal. On the destination use `SYNEDRIA_HOME="$HOME/.synedria-check" synedria restore PATH --project PROJECT` with an unused directory. Use the same environment setting for status and demo. Compare digest, roster, project, decisions and revocations. Restore separate settings and reauthorize any providers independently. Keep the old host stopped. If rolling back, first reconcile later writes and unsent notifications with the old host. Never overwrite a newer workspace.
5. **72-hour sampling.** With a healthy Studio and a recent verified snapshot, use `synedria soak --hours 72` in another terminal on an awake host. It checks local health, database, unresolved work, snapshot age and configured export presence every five minutes. A failed check, gap over six minutes or insufficient samples fails the run. A short smoke test cannot certify 72 hours. Track real usage and duplicate effects separately. This sampler does not call providers.
6. **Evidence.** Open the public benchmark. Send only each case question to each arm under equal permissions and budgets. Keep the rubric and outcomes hidden. Compare a single model, a council without memory and a council with approved memory. Have an independent reviewer grade de-identified responses. Export grades, coverage, cost and latency separately. The 20 synthetic cases and six offline checks do not establish a quality advantage.
7. **Stop conditions.** Halt rollout on data loss, unexpected external disclosure, duplicate paid calls, use of revoked memory, or a failed restore. Verify local-only routing and permissions on the target network before handling restricted data. Live integrations, human judgments, long-run stability and independent safety review are separate from CI.

**中文操作**　先停寫、備份並另存私人設定。安裝後執行 `synedria acceptance`，確認九步與還原檢查都通過。若要測真實四席，在允許外送的機器執行 `synedria acceptance --live`，讀完提示後輸入 LIVE 才會呼叫，最多九次，可能計費。兩輪的 `common_overlap_ms` 都應大於零，這代表四個 CLI 工作時段有重疊。搬機請還原到全新目錄，核對摘要、成員、核准與撤銷紀錄後再切換。原機維持停寫。另開終端機執行 `synedria soak --hours 72`，檢查每五分鐘取樣的健康狀態，期間避免主機休眠。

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
