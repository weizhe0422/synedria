# Synedria Community Edition v1.0.0-rc.1 · Operator guide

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

## Recovery and comparison

- Go to 議會營運 or open a recent job. A blocked job failed a policy check. Inspect the reason and start a fresh preview after resolving it. An unknown call might already have reached the provider. Compare its history before deciding whether to retry. Use 結案，不重送 and confirm to permanently close an unresolved job or a queued one. The owner, time, previous state and trace are retained. Running jobs cannot be closed. Closing does not recall earlier requests, issue refunds or turn an incomplete meeting into consensus.
- Wait for notifications to drain. Run `synedria snapshot`, then `synedria drill /absolute/path/to/snapshot` or choose 備份 → 驗證還原. New snapshots already run the same restore procedure against a throwaway workspace before rotation. The drill compares database digest, selected project and roster. Allow space for temporary copies. For older backups, an absent marker means no recorded rehearsal. It says nothing about current freshness. Keep a separate encrypted offline copy, the correct project name and private configuration. Never restore into a live workspace.
- If an older version cannot export because of a stuck job, stop writers and privately copy the entire data directory first, including sidecar files. Upgrade the application only, inspect the unresolved job in Studio, resolve or close it and make a verified snapshot. Never publish a workspace, token, backup or live transcript.
- In 反思與重演, check configuration differences before grading. 回填策略效果 records one local owner judgment, with rationale, for a replay that applies a different strategy. 策略記憶 shows the sample and how many comparisons had other changes. No automatic approval or ranking. Token counts refer to provider input and output fields only. Separately metered cache usage is excluded. USD is reported by the provider when available. Coverage is known reports over recorded attempts. A partial subtotal is not a bill. Unknown price stays unknown.
- 在「議會營運」選擇待核對任務。結案後不可恢復，已送出的呼叫仍可能計費。在「備份」按「驗證還原」檢查快照，搬機前另存設定與密鑰。重演若改了記憶、席位或會中補充等條件，請在人工評分時一併考量。

## Studio · Reflection Agent, Strategy Memory and Council Replay

1. Open a completed meeting → 反思與重演. The local rule agent flags retries, skipped/delegated reviews, citation checks and missing outcomes. Step numbers link observations to the original report. Optional single-seat reflection sends a process summary through the standard model preview. It excludes question text, answers and project memories. A model response cannot approve a strategy.
2. Choose 送審策略. Review in 決策簿 → 策略記憶. The owner approves or rejects a fixed checklist and may revoke approval. History lives in the original job, scoped by project and identity. No schema migration. Keep a fresh snapshot and private configuration. Restoring an earlier snapshot may lose later revocations. Reconcile them before accepting a restore.
3. Select one approved method for a fresh Studio roundtable or replay. Default is none. The selected method applies after independent proposals, including synthesis. Approval is checked again on confirmation and between batches. Revocation cannot recall data sent to a running provider.
4. For a controlled rerun, open an original Studio quick, standard or blind council in the same demo/live mode, without skills, cases or follow-ups. Preview the original question, seat order, language and frozen research excerpts. Research must remain enabled for these excerpts. No new search, old answers, meeting notes, project memories or later outcomes are imported. Check the original prompt for embedded answers yourself. Live confirmation can incur provider charges.
5. Open the new meeting → 反思與重演 for side-by-side final answers, version, memory count, parallelism, review gaps, citation flags and summed step times. Model settings, prompts, live interventions and provider versions may differ. For a closer comparison run twice from the same original, once without a strategy and once with one. No automatic winner, cost estimate or quality guarantee.

## Beta 5 · Decision review

Open a completed job in 工作台 → 決策報告. The summary shows the opening three nonblank lines of the final answer (up to 720 characters). Expand the full text to review limitations. Compare independent proposals with named or revealed reviews. A skipped review is a gap. Use 標記立場變化 to record an observation yourself. The system does not infer a vote.

Use 新增主張與判讀 to link a claim with one exact quote and choose 支持, 矛盾, 不足 or 待查. Record the reason. Use 記錄決策 to propose an entry. Approval remains separate. 決策簿 → 報告與回訪 attaches results to the current approved version. Earlier outcomes retain their memory ID after replacement or revocation. To correct an annotation, append a note referencing its number. The Studio API permits up to 200 annotations per meeting. Annotations remain local and are excluded from automatic memory selection. They are included in database backups. This is an application-level history, not tamper-proof storage.

**Restore check.** The vault restore command records snapshot time and digest in the destination database directory. Compare decisions with an independent current record before accepting the prompt on the dashboard or backup page. Meeting memory selection stays off while pending or when its index or revision checks fail. Direct file copies, manual searches, pasted text and separate tools are outside this guard. Restoring an old snapshot cannot identify later changes by itself.

**Health.** 成員管理 uses live traces from the latest 30 jobs for this owner and project. New Studio previews hold a seat for 15 minutes after its most recent quota, authentication or rate-limit signal. This local advisory cannot verify actual balance, provider recovery time or health of another seat sharing the account. Existing jobs, intentional recovery and other entry points remain independent.

**Evaluation.** Compare one solo answer without memory, a council without memory and the same council with memory. Fix topic, budget, model versions and tools. Blind-grade in benchmark.html with a separate reviewer. Count checked references and stale references. A zero denominator exports null. Track cost and time separately. The local compare command exports blank grade fields and anonymized final answers for completed meetings. Do not upload private text to public tools.

## Recover a Studio council

Stop the old Studio after active calls finish. Run `synedria snapshot`, install the update and restart with the same workspace, connectors and live/demo flags. Check the job in 工作台 or 議會營運. Inspect the original topic, per-attempt metadata, per-seat source IDs and any saved answers. Times use the last attempt and approximate starts to the second. Missing historical fields are unknown. Diagnostic labels are hints, not proof. No raw stderr is included in the inspector.

For owner-created Studio roundtables without LINE, Room or incident mode, confirm one uncertain call at a time. Retry can incur duplicate charges. Skip applies only to peer reviews. Replacement is limited to another existing participant in named standard reviews. These two alternatives mark the result degraded. Subsequent unstarted steps, including synthesis, can incur charges. Other uncertain calls require separate confirmation. Input, policy, environment and roster checks still apply. Beta 4 calls keep their original input format. No automatic replay on upgrade.

工作台開啟中斷任務 → 核對席位與時間軸 → 選擇復原方式 → 確認費用。舊版沒記錄的錯誤細節無法回補。研究來源總數與本席收到的摘錄數可能不同，獨立提案不提供研究摘錄。

[Discord Council · Setup guide](DISCORD.md) · Optional owner-only threads with per-seat webhooks, pause, notes and Studio controls. No LINE required. Live Discord delivery pending verification.

[Read-only Research Agent](RESEARCH.md) · Release candidate · [CE release notes](https://github.com/weizhe0422/synedria/releases/tag/ce-v1.0.0-rc.1) · [Previous releases](https://github.com/weizhe0422/synedria/releases)

Community Edition continues the 4.0.0 codebase under a separate version series. The website installer follows the current CE release candidate. Use the explicit `ce-v1.0.0-rc.1` tag for a pinned release. Compare versions only within a series. Drain jobs, stop services and back up your workspace and private configuration before switching. Schema 5 and 6 remain unchanged.

Use the installed command (~/.local/bin/synedria) or ./synedria from a checkout. Start with setup. For upgrades, drain pending work, cancel drafts, stop the old server and keep a verified snapshot before switching versions. Existing Schema 6 users need no schema change. Schema 5 users can opt in via synedria upgrade-cases while stopped.

## Agent Operations

In Studio, open 議會營運 as owner. The foreground view polls every two seconds. It shows queued, paused and running councils, per-seat timing, saved responses awaiting ordered publication and the most recent completed run when idle. The intervention list links to uncertain calls, pauses, pending team proposals, candidate memories and Schema 6 case reviews. Open an item to inspect before acting. Approving a proposal only fills the composer. Memory changes require the chair to be idle. A review acknowledgment keeps the warning in the case record.

Quick, roundtable and blind councils launched through the shared Studio worker can overlap independent seats. Reviews wait for all proposals. A batch stops before a repeated backend configuration. Maximum four seats, one council at a time. The preview freezes the maximum. Run `SYNEDRIA_PARALLEL=1 synedria serve` for serial execution or choose 2–4. This changes peak demand, not the call budget. Use 1 for constrained local endpoints. Solo, debate, team, final summaries and legacy CLI stay serial. Streaming drafts are not merged across workers.

A pause stops the next batch. Already dispatched calls may cost money. Notes apply to subsequent batches only and are disabled in blind mode. A failed wave retains completed responses and prevents synthesis. No automatic replay. After a crash start the same service to quarantine interrupted calls, drain other work and stop the service. Run `synedria recover ID` with the original mode flags such as `--live` and, if used, `--line` or `--openab`. Review each uncertain seat before typing RETRY. All uncertain calls in that wave may be billed again. Saved inputs must still match. Discord delivery is not replayed. Check Studio.

## Team access on a private host

One trusted OS operator owns the data directory and Studio token. Keep Studio on loopback. Give each collaborator a separate local tunnel through an approved private access service without access to the host filesystem. Do not share shell access, the owner token or terminal logs. No hosted tenancy, SSO or public authentication gateway is included.

    synedria member Ada observer
    synedria member Lin proposer
    synedria member Lin revoke

Each grant prints a new token once. Reissuing a name rotates its token and withdraws pending requests. Names are persistent identities. Do not recycle them. An observer sees aggregate metrics including seat names, rates and verdict counts. A proposer can also see their own requests and submit up to ten pending topics. Only the owner can read transcripts, open cases, change policy or run a meeting. Studio members cannot use /api/v2, LINE or MCP through their token. CLI and stdio MCP remain trusted OS operations.

Open 監控中心 and refresh to review requests. Approval copies text into an editable draft. Only the separate preview and confirmation authorize a run. Denial and duplicate approval leave no executable job. No infrastructure changes or SQL commands run from a proposal.

## Policies, estimates and traces

Set a planned-call ceiling (1–12) and optional USD rates per million input and output tokens. Save only after jobs drain. A policy revision invalidates previous previews and interrupts remaining steps of older jobs. The ceiling counts planned steps, not manual retries or provider-internal calls. It cannot cap invoices. The secret pattern filter covers common credentials only. Redact input yourself.

Use SYNEDRIA_LOCAL_ONLY=1 synedria serve --live with loopback Chat Completions endpoints to exclude CLI, plugins, external model URLs, LINE and OpenAB. Verify the local server's own network policy independently. Do not send employer data without authorization.

The dashboard polls every five seconds. The environment filter applies to traces and latency among the most recent 80 jobs. Decision counts cover the entire active case journal. Percentiles use nearest rank on recorded durations. Retries show the latest attempt and cumulative count. Nonstreaming Chat Completions responses can supply token totals. Missing usage is excluded. Prices apply one current rate pair across seats. Treat costs as partial estimates. Raw transcripts remain in the private meeting store.

Use 建議流程 for rule-based routing. Incident and sensitive topics prompt manual review. Find similar cases by title overlap, decision key and text rank. No embedding service is required and retrieval never adds old outcomes to blind prompts.

## Recovery

The separate private/control.sqlite file contains hashed member credentials, proposals, policy revisions and access events. Standard snapshot exports deliberately exclude it. Back up the full private directory separately on encrypted storage while stopped. After a standard restore reapply limits and issue new tokens before resuming traffic. A fresh workspace defaults to 12 steps. To roll back before accepting new work, restore the pre-upgrade snapshot to an empty directory with the previous launcher. Preserve newer records separately. Do not replay uncertain calls.

## Review inbox

Lock a decision in an incident case. Add assumptions, predictions, dissent or refutation conditions, one per line. Supply an ISO date with zone such as 2027-01-15T09:00:00+08:00. Record a verdict against an item with a reference to evidence. Studio refreshes the visible dashboard every minute. An invalidated assumption, missed prediction, confirmed dissent, satisfied refutation condition or overdue date raises a warning. Upcoming covers seven days. Open counts unresolved items. Tracked does not imply correctness.

Marking a warning reviewed appends a revision. It leaves the original warning visible in the case. New activity or a changed warning list resurfaces it. No unattended paid calls, automatic approval or outbound alerts. Use synedria reviews for local JSON or synedria reviews --details for decision text. Avoid logging the latter.

## External agents / MCP

After upgrade-cases, set a trusted local MCP client's stdio command to the absolute launcher path. For example, replace the path in this client configuration.

~~~json
{"mcpServers":{"synedria":{"command":"/absolute/path/to/synedria","args":["mcp"]}}}
~~~

The child inherits your local workspace. Set SYNEDRIA_HOME explicitly for a non-default workspace. list_reviews accepts optional integer offset, returns 50 rows per page, and exposes IDs, dates, status and counts. Only args ["mcp","--details"] enables read_decision with a case id. Decision text and items may contain private material. The client can send tool responses to its provider even if Studio runs locally. Use only approved clients. No raw evidence tool, network listener, meeting creation, approval or shell tool. Read-only SQLite access is scoped to the active owner and project. Protocol tested with synthetic JSON-RPC exchanges.

## Meta Muse

Use ordinary councils for public or synthetic questions. Live incident review remains loopback-only. Meta requires its own Model API access. The optional preset starts disabled. Skip add if the profile already exists.

~~~sh
synedria muse add
synedria muse key
synedria muse check
synedria muse test
synedria agent enable Muse
~~~

Use add --model MODEL_ID to override muse-spark-1.3. The key command saves a private plaintext 0600 file bound to https://api.meta.ai/v1/chat/completions. Alternatively skip key and supply KAIROS_MUSE_KEY in the process environment. check validates configuration offline. test requires TEST and sends one potentially billable synthetic prompt. No automatic retry. Disable with synedria agent disable Muse. Do not export confidential records.

## macOS login service

~~~sh
synedria service preview
synedria service install
synedria service status
synedria health
synedria service remove
~~~

Install when Studio is stopped. One LaunchAgent per user starts at login, with restart throttled to 30 seconds. Default is demo. Install with --live and confirm LIVE for model calls. Add --line only after binding LINE and configuring a stable HTTPS tunnel independently. The service pins the installed version and Python, remembers SYNEDRIA_LOCAL_ONLY, and does not copy terminal secrets or custom PATH. Remove and reinstall on upgrades. Do not run both machines at once. No wake-from-sleep, pre-login boot, tunnel management or hung-process recovery. Inspect service.err and service.out in the workspace. Limit log retention locally.

Health checks the Studio homepage, SQLite quick_check, unknown jobs, snapshot freshness (two hours) and presence of the latest configured export. Pass --port if needed. Exit 1 also occurs before the first snapshot. A healthy report cannot prove API login, public webhook reachability or restore readiness. Keep uncertain model calls quarantined. For a Mac mini, rehearse login, reboot, network loss and 72 hours of operation on the target host.

## Automatic encrypted copies

Install cryptography in the launcher's Python environment. Prepare an existing private destination on a filesystem supporting hard links and a separate owner-only password file (0600, at least 14 characters, single line, UTF-8). Keep a recovery password separately. Never commit either.

~~~sh
synedria backup-auto /Volumes/Backup/synedria /absolute/path/to/password-file
synedria backup-auto off
~~~

The first command creates a test export before enabling. The running service attempts the newest snapshot every two minutes, with new local snapshots about hourly when idle. Failed destinations are retried with the latest snapshot. Exported files are retained until manually removed. Protect and monitor disk space. Local workspace and ordinary snapshots remain plaintext. Use unseal ARCHIVE EMPTY_NEW_PATH, then drill PATH and restore PATH --project NAME into a separate empty workspace. Reconfigure credentials and services manually. See MIGRATION.md for cutover. Roll back using the previous installer and a separate pre-upgrade snapshot. Reconcile newer writes before switching.
