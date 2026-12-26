# Synedria Community Edition v1.0.0-beta.4.1 · Operator guide

## Recover a Studio council

Stop the old Studio after active calls finish. Run `synedria snapshot`, install the update and restart with the same workspace, connectors and live/demo flags. Check the job in 工作台 or 議會營運. Inspect the original topic, per-attempt metadata, per-seat source IDs and any saved answers. Times use the last attempt and approximate starts to the second. Missing historical fields are unknown. Diagnostic labels are hints, not proof. No raw stderr is included in the inspector.

For owner-created Studio roundtables without LINE, Room or incident mode, confirm one uncertain call at a time. Retry can incur duplicate charges. Skip applies only to peer reviews. Replacement is limited to another existing participant in named standard reviews. These two alternatives mark the result degraded. Subsequent unstarted steps, including synthesis, can incur charges. Other uncertain calls require separate confirmation. Input, policy, environment and roster checks still apply. Beta 4 calls keep their original input format. No automatic replay on upgrade.

工作台開啟中斷任務 → 核對席位與時間軸 → 選擇復原方式 → 確認費用。舊版沒記錄的錯誤細節無法回補。研究來源總數與本席收到的摘錄數可能不同，獨立提案不提供研究摘錄。

[Discord Council · Setup guide](DISCORD.md) · Optional owner-only threads with per-seat webhooks, pause, notes and Studio controls. No LINE required. Live Discord delivery pending verification.

[Read-only Research Agent](RESEARCH.md) · Public beta · [CE release notes](https://github.com/weizhe0422/synedria/releases/tag/ce-v1.0.0-beta.4.1) · [Previous releases](https://github.com/weizhe0422/synedria/releases)

Community Edition continues the 4.0.0 codebase under a separate version series. The website installer follows CE beta. Use the explicit `ce-v1.0.0-beta.4.1` tag for a pinned release. Compare versions only within a series. Drain jobs, stop services and back up your workspace and private configuration before switching. Schema 5 and 6 remain unchanged.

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
