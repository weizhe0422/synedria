# Synedria Community Edition v1.0.0-rc.1

**RC1 · Release candidate for testing.** The default installer now selects RC1. Try `synedria acceptance` for an isolated, offline nine-step check. Switch core Studio controls with **EN / 繁中**. [Field checklist](RELEASE-CHECKS.md) · [20 bilingual cases](https://weizhe0422.github.io/synedria/benchmark.html) · [Beta 7](https://github.com/weizhe0422/synedria/releases/tag/ce-v1.0.0-beta.7)

**Beta 7 · [Reliability and recovery](https://weizhe0422.github.io/synedria/#reliability)**. Close blocked or uncertain jobs without resending a model call. Snapshots pass an isolated CLI restore before rotation. Review changes, provider usage and human ratings on strategy replays. [Release checks](RELEASE-CHECKS.md) · [Operator guide](docs/OPERATIONS.md)

**Beta 6 · [Strategy Memory, Reflection Agent and Council Replay](https://weizhe0422.github.io/synedria/#strategy)** — Review a completed meeting locally, approve a reusable review method and preview a fresh run with the original question and frozen excerpts. [Limits and procedure](docs/OPERATIONS.md)

**Beta 5 · Evidence & Decision Review** · [Inspect public GitHub files](docs/RESEARCH.md), compare proposals with peer reviews, save human evidence judgments and attach outcomes to approved versions. [Studio screenshot](https://weizhe0422.github.io/synedria/#evidence) · [Three-arm benchmark](https://weizhe0422.github.io/synedria/benchmark.html)

**Reliability Update** · Open an interrupted Studio council to inspect the timeline, source IDs and saved responses. Confirm a targeted retry or skip a peer review. Named reviews can be reassigned to another existing seat. [Recovery guide](docs/OPERATIONS.md)

[![Community Edition v1.0.0-rc.1](https://img.shields.io/badge/Community_Edition-v1.0.0--rc.1-0e766e?style=flat-square)](https://github.com/weizhe0422/synedria/releases/tag/ce-v1.0.0-rc.1) [![Public Beta](https://img.shields.io/badge/Public_Beta-854d0e?style=flat-square)](https://github.com/weizhe0422/synedria/releases/tag/ce-v1.0.0-rc.1)

Bring your AI agents together. Remember why you decided.

**[Download CE RC1 ZIP](https://weizhe0422.github.io/synedria/Synedria-CE-1.0.0-rc.1.zip)** · [Install](https://weizhe0422.github.io/synedria/) · [Release notes & checksums](https://github.com/weizhe0422/synedria/releases/tag/ce-v1.0.0-rc.1) · [Release history](https://github.com/weizhe0422/synedria/releases)

**New in Beta 4 · [Research Agent](docs/RESEARCH.md)** — Search public sources, choose snippets and audit exact quotations after independent proposals. Off by default. [Studio screenshot](https://weizhe0422.github.io/synedria/#research).

**Beta 3 · [Agent Operations](docs/OPERATIONS.md#agent-operations)** — Run up to four independent seats together, watch live progress in Studio and resolve pauses, interrupted calls and reviews from one owner inbox. [See the Studio demo](https://weizhe0422.github.io/synedria/#operations).

[Discord Council · Setup guide](docs/DISCORD.md) · Optional owner-only threads with per-seat webhooks, pause, notes and Studio controls. No LINE required. Live Discord delivery pending verification.

> New here? Start with the CE release candidate above. GitHub’s Latest label on 4.0.0 refers to the legacy series.

Community Edition continues the 4.0.0 codebase under a separate version series. The website installer follows the current CE release candidate. Use the explicit `ce-v1.0.0-rc.1` tag for a pinned release. Compare versions only within a series. Drain jobs, stop services and back up your workspace and private configuration before switching. Schema 5 and 6 remain unchanged.

Open Observatory for per-turn evidence, usage estimates, team approvals and outcome counts. Choose a single answer or a council with a rule-based route suggestion.

[CE operations guide](docs/OPERATIONS.md) · Review inbox, read-only MCP, optional Meta Muse, macOS login service and encrypted snapshot exports.

Search local cases, trace evidence lines and revisit disputed assumptions. [Review guide](docs/INCIDENT.md) · [Five-arm pilot](docs/INCIDENT-PILOT.md). Existing Schema 6 workspaces need no migration. Drain jobs before updating.

[Incident Council](docs/INCIDENT.md) · [Five-case pilot](docs/INCIDENT-PILOT.md)

Investigate an incident with independent first answers, replay only the evidence recorded by a cutoff, and track which predictions held up. Run `synedria upgrade-cases` with the service stopped to enable the optional journal.

[Live Council · Decision Memory · Open Benchmark](docs/COUNCIL.md)

[Synedria · Install and explore](https://weizhe0422.github.io/synedria/)

```sh
curl -fsSL https://weizhe0422.github.io/synedria/install.sh | sh
```

Inspect the installer before running. Start with `~/.local/bin/synedria start`. For a source checkout, follow the instructions below.

A single-owner, self-hosted workspace for comparing proposals, challenging assumptions and keeping a record of decisions. [繁體中文](README.zh-TW.md) · [API & providers](docs/API.md) · [Migration](docs/MIGRATION.md) · [Trust boundaries](SECURITY.md)

[Architecture](docs/ARCHITECTURE.md) · [Contribution guide](CONTRIBUTING.md) · [Local test coverage](RELEASE-CHECKS.md) · [Apache-2.0](LICENSE)

**Evaluation build.** Start in demo mode with synthetic data. Keep Studio on localhost. Real providers require separate credentials and can incur charges.

![Synedria Studio with simulated jobs](docs/studio.png)
## Start without accounts

Use Python 3.11+ on Linux or macOS. No pip install is required for the default app. Run from the unpacked directory.

```sh
chmod +x install.sh synedria tests.sh
./install.sh
./synedria start
```

![Console selection example rendered from a terminal session](docs/console.png)

Choose a display name, project, ordered seats, discussion format, port and startup preference. Use arrows and Space to select members, Enter to proceed and Y to create. Keep Demo selected for offline testing. Real mode requires LIVE on startup. [Installation notes in Traditional Chinese](docs/INSTALL.zh-TW.md).

Visit the displayed URL (default http://127.0.0.1:8891/) and paste the private token printed in an interactive terminal. In a second terminal in the same directory, use `./synedria token` if needed. Select a team, enter a question, select 預覽會議 (preview) and confirm. Demo uses scripted text, writes real local records and never calls models. Studio labels and meeting prompts currently use Traditional Chinese. Close with Ctrl+C when the queue is idle.

The default data directory is ~/.synedria. To isolate a new project, set SYNEDRIA_HOME in every terminal before initialization. Never point it at your old personal install. For a new workspace with a custom project:

```sh
export SYNEDRIA_HOME="$HOME/.synedria-research"
./synedria init --project Research
./synedria agent check
./synedria serve
```

The local server defaults to simulation. Stop it before changing modes. Use `./synedria serve --live` to enable actual providers after inspecting their permissions, prices and privacy terms. Running the server can pick up already confirmed queued jobs. New jobs require confirmation in the originating channel within 180 seconds. The Studio owner token holder has owner rights including confirmation. Only one pending draft per owner is kept. Default ports are 8891 for Studio, 8787 for optional messaging, and 8790 for optional OpenAB.

## Meetings

| Mode | Studio | Sequence for four participants |
|---|---|---|
| Quick | 快議 | Four proposals, then summary |
| Roundtable | 圓桌 | Proposals, named critiques, summary |
| Blind | 盲評 | Pseudonymous review excluding self, then summary |
| Debate | 辯論 | Advocate, challenger, reviewer, judge |
| Team | 分工 | Assign, write, review, integrate |

Solo accepts one seat. Other modes accept 2–8 unique names, up to 12 steps. Debate requires four. Blind review needs three distinct backend configurations or more. Authors can be identifiable from their writing. Raw transcripts retain identities. Team delivers text. Inspect status, elapsed milliseconds, character count and attempts in recent jobs. Review structural checks separately from factual correctness. Continue or switch to debate from a completed job. The original question and up to 600 characters of selected complete summary lines cross the boundary. Older truncated history cannot be reconstructed automatically.

Templates live in app/teams.json. Copy to $SYNEDRIA_HOME/teams.json for overrides. A template selects mode and roster, and supplies a writing hint. It never changes an existing question. A skill is a trusted, local instruction of up to 360 characters stored in skills/NAME.txt under the data root. It does not grant tools or permissions.

## Providers

The default four adapters call independently installed executables claude, codex, agy and grok. Confirm each vendor's CLI flags, login and available model names on your host. Change the sample Gemini model in Studio if needed. The enabled flag expresses configuration, not provider connectivity. Do not supply confidential data to external services.

Example local Chat Completions endpoint (replace the model tag with one served locally). Add two distinct profiles or combine with an existing CLI. Select the desired participants in Studio. The legacy --line on flag enables Studio and messaging participation.

```sh
./synedria agent add Local --adapter chat --endpoint http://127.0.0.1:11434/v1/chat/completions --model llama3.2 --role Reviewer --personality Concise --line on
```

For a remote provider use HTTPS with a complete /chat/completions path and set KAIROS_NAME_KEY in the server environment, replacing NAME with the uppercase profile ID. Keep secrets outside source control. Local HTTP only permits 127.0.0.1 and sends no bearer header. See [provider example](docs/API.md) for trusted local plugins.

## Knowledge and evidence

`./synedria ingest notes.txt` imports printable UTF-8 up to 64 KB as reviewable kb.* fragments. Review in 專案記憶. Only approved, current project items appear in search. Ingestion is local owner input, not verified attribution. Reimporting changed documents creates new keys. Revoke old fragments manually. `./synedria search Oracle` uses a transient FTS5 trigram index and substring fallback. Meeting selection separately uses lexical relevance, up to five memories and 1,200 characters. Review the actual list before confirming. Candidate approval uses version checks and an atomic event log.

For [M4]「verbatim quote」-style references, the audit matches at least eight exact characters against injected M4. No automatic web lookup, factual entailment, completeness check or hallucination guarantee. `./synedria compare ID1 ID2` creates a local human grading kit for completed meetings with identical questions. [Regression case](REGRESSION.md).

## Optional connectors

Bind a verified owner while stopped using `./synedria link-line`. Then `./synedria serve --live --line` runs the messaging service alongside Studio. Publish only the required webhook paths through a separately managed reverse proxy. For OpenAB install your own Switchboard, configure the kairos-lab room on loopback 8790 and store the room key at config/secrets-room.key in the data root with mode 600. Add --openab to a live server. When disabled, published means local persistence. See [channels](CHANNELS.md) for experimental additional platforms.

## Docker demo

```sh
docker compose up --build -d
docker compose exec studio ./synedria token
docker compose down
```

Run the last command only after use. Data lives in a named volume. The container recipe targets local demo or compatible HTTP providers, with only host loopback port 8891 published. Host CLI binaries, accounts, and host loopback services are not inside the container. Do not expose Studio publicly.

## Development

Run ./tests.sh and node --check app/app.js. Discord verification optionally needs cryptography. The workflow defines Linux and macOS tests plus a Docker smoke job. See [architecture](docs/ARCHITECTURE.md) and [release notes](CHANGELOG.md). The supported entry point is ./kairos. Historical filenames remain for schema compatibility. Do not run old entry points directly.

Apache-2.0 for original project code. Third-party models, CLIs, OpenAB, operating systems and cloud services are separately distributed and subject to their own terms.
