# Local API v2

POST JSON to http://127.0.0.1:8891/api/v2 with Content-Type application/json and Authorization Bearer followed by a space and the token from ./synedria token. The UI's /api endpoint is private. See examples/sdk.py for a standard-library client and run python3 examples/client.py for read-only status.

| op | additional keys | success |
|---|---|---|
| state | none | project, environment, agents, jobs, meetings, memories, templates, backups |
| read | id, full 16-character meeting ID | list of seq, who, text, time, published |
| audit | id | status, checks, evidence, environment, metrics. Older optional fields may be null |
| search | query | up to 20 approved matches |
| draft | request_id, mode, agents, topic | text preview and code |
| confirm | fresh request_id, code | text and id when accepted |
| cancel | fresh request_id, code | text |

Modes are quick, roundtable, blind, debate and team. Topic limit 8,000 Unicode code points. Optional draft fields are `language` (auto, en, zh-TW) and `memory_budget` (standard, none, expanded). Standard includes up to 5 approved relevant records and 1,200 content characters. Expanded permits 12 and 7,200. None disables approved memory selection only. Draft settings are fixed at confirmation. Request IDs are unique 8–64 character ASCII letters, digits, underscores or hyphens. Successful draft and confirmation events are deduplicated, returning duplicate true on replay. Check state after a lost response. A new draft replaces the current one. Show the full draft to the owner before confirming within 180 seconds. A 200 response may contain a business refusal without an ID. HTTP 400 indicates invalid input, 403 invalid token and 409 concurrent administration. Do not retry blindly. Contract applies to v2.x. Extra fields may appear.

## Provider SDK 1

Local plugins have the OS privileges of the user. Only install reviewed code in a private directory. Example from the source root:

```sh
d="${SYNEDRIA_HOME:-$HOME/.synedria}/private/plugins"
mkdir -p "$d"
install -m 600 examples/echo.py "$d/echo.py"
./synedria agent add Echo --adapter plugin --model echo --role Tester --personality Precise --line on
```

In live mode, Python -I starts the selected script in a temporary directory. Read a single JSON object from stdin with protocol 1, agent and prompt. Write one JSON object with protocol 1 and nonempty text to stdout and exit zero within 240 s. No extra stdout. Size limit 128 KiB for the envelope and 20,000 characters for the text. The plugin may receive KAIROS_PLUGIN_ECHO_KEY, replacing ECHO with its uppercase plugin ID. It has filesystem and network access. The demo never invokes plugins. echo.py returns the prompt length only.
