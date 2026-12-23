# Synedria 3.0 · Operator guide

Use the installed command (~/.local/bin/synedria) or ./synedria from a checkout. Start with setup. For upgrades, drain pending work, cancel drafts, stop the old server and keep a verified snapshot before switching versions. Existing Schema 6 users need no schema change. Schema 5 users can opt in via synedria upgrade-cases while stopped.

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
