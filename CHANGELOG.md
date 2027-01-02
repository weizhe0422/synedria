# Synedria Community Edition v1.0.0-rc.1

- Feature freeze. Keep Beta 7 recovery behavior, SQLite schemas and historical tags. Mask the launch token by default. Use `synedria token` privately.
- Toggle English and Traditional Chinese for core Studio controls. Discussion text, confirmations from the server and some advanced views stay in their original language.
- Include a disposable acceptance check and a five-minute health sampler. The real four-provider check needs explicit terminal confirmation. No silent paid calls.
- Expand the bilingual public benchmark to 20 synthetic cases with 5 criteria each. Keep the separate five-case pilot. No public model score is implied.
- Add upgrade and rollback rehearsals using pinned Beta 6 and Beta 7 packages. See [release checks](RELEASE-CHECKS.md) for scope and outstanding field evidence.

# Synedria Community Edition v1.0.0-beta.7

- Owner-only, revision-bound closure for queued, blocked and uncertain work. Kept Schema 5/6 and earlier CE recovery signatures.
- Run a real isolated restore on every new snapshot, compare the project, digest and roster before promotion, and let users repeat a drill in Studio. Keep the last good backup if a rehearsal fails.
- Compare replay settings before judging a strategy. Human scores are one per replay and stay local. Expose reported input/output tokens and USD with coverage. Classify HTTP, timeout and CLI failures without storing raw diagnostics.
- Exercise lock contention, strategy revocation, partial failure, replay grading and optional Discord SDK in regression tests. No stable release or effectiveness claim.

# Synedria Community Edition v1.0.0-beta.6

- Reflection Agent flags workflow gaps locally. An optional seat reviews process metrics after confirmation.
- Strategy Memory keeps candidate, approval, rejection and revocation events separate from approved facts. Strategies are opt-in and applied after independent proposals.
- Council Replay creates a new meeting from the original question and frozen excerpts. Compare summaries and trace counts. Current model settings apply.
- Existing database schemas and historical releases are preserved.

# Synedria Community Edition v1.0.0-beta.5

**Beta 5 · Evidence & Decision Review** · [Inspect public GitHub files](docs/RESEARCH.md), compare proposals with peer reviews, save human evidence judgments and attach outcomes to approved versions. [Studio screenshot](https://weizhe0422.github.io/synedria/#evidence) · [Three-arm benchmark](https://weizhe0422.github.io/synedria/benchmark.html)

- Studio adds a decision report, side-by-side views, decision diffs and append-only annotations within the existing job record. No schema change.
- New Studio meetings pause seats with recent quota, rate or authentication signals. The 15-minute local window does not query account balances.
- Vault restore adds a snapshot review prompt and pauses automatic meeting memory selection until acknowledged.
- Beta 4 and 4.1 recovery keeps existing input formats when workspace settings match. Back up first. No automatic replay.
- REL-001 uses synthetic failures. The public benchmark does not assert live model superiority.

# Synedria Community Edition v1.0.0-beta.4.1 · Reliability Update

**Reliability Update** · Open an interrupted Studio council to inspect the timeline, source IDs and saved responses. Confirm a targeted retry or skip a peer review. Named reviews can be reassigned to another existing seat. [Recovery guide](docs/OPERATIONS.md)

- Preserve Beta 4 input signatures under unchanged settings. New calls capture safe error categories and phase guidance. Skips and delegated reviews are explicitly degraded.

# Synedria Community Edition v1.0.0-beta.4 · Research Agent

- Owner-only, opt-in GET tools for Brave, Wikipedia and public GitHub repository search.
- Select evidence at preview, disclose after independent seats and inspect exact citations in meeting history.
- No schema change. No automatic web access, model-directed actions or full-page retrieval.

# Synedria Community Edition v1.0.0-beta.3 · Agent Operations

- Parallel Council for independent proposals and peer reviews, with ordered publication, separate usage and recovery checkpoints.
- Live owner dashboard and a unified intervention queue in Studio. Pause and notes apply at batch boundaries.
- No migration for Schema 5 or 6. Drain work, stop services and back up first. See [operations](docs/OPERATIONS.md#agent-operations).

# Synedria Community Edition v1.0.0-beta.2 · Discord Council

- Optional dedicated Nyx Gateway bot and channel webhook. Owner-only threads, six meeting modes, individual seat markers, pause/resume and notes.
- Follow up using a completed Discord meeting, check review counts and monitor the same job in Studio. Existing LINE and DM commands retained.
- No database migration. Stop services and back up before updating. SDK transport simulated only. See [Discord setup](docs/DISCORD.md).

# Synedria Community Edition v1.0.0-beta.1

Public beta · [CE release notes](https://github.com/weizhe0422/synedria/releases/tag/ce-v1.0.0-beta.1) · [Previous releases](https://github.com/weizhe0422/synedria/releases)

Community Edition continues the 4.0.0 codebase under a separate version series. The website installer follows CE beta. Use the explicit `ce-v1.0.0-beta.1` tag for a pinned release. Compare versions only within a series. Drain jobs, stop services and back up your workspace and private configuration before switching. Schema 5 and 6 remain unchanged.

CE uses ce-v tags. After CE 1.0.0, patches fix bugs, minor releases add compatible features and major releases signal incompatible public interface changes. Historical releases keep their original tags and artifacts.

# 4.0.0 · Decision Observatory

- Inspect per-turn memory and evidence identifiers, latency, attempts and optional reported usage. Filter demo vs live.
- Grant local observers and proposers scoped access. Owner review stays separate from execution.
- Enforce planned-call limits and reject stale policy previews. Suggest solo or council workflows.
- Find related cases with local text and title ranking. Count outcomes by item and latest verdict.
- Existing meeting schemas are unchanged. Read the [operator guide](docs/OPERATIONS.md) for the separate private control store.

# 3.0.0 · Decision follow-up

- Studio review inbox with seven-day lookahead, append-only acknowledgement and renewed warnings.
- Local read-only MCP with an explicit decision-text switch. No raw evidence tool.
- Opt-in Meta Muse profile, offline checks and a confirmed synthetic API test.
- macOS LaunchAgent, health command and optional encrypted backup copies.
- Schema 6 stays compatible. See [operations](docs/OPERATIONS.md) before upgrading.

# 2.4.0 · Decision review

- Review due dates, disputed assumptions, predictions, dissent and refutation conditions. Compare same-key decisions across cases and search local history.
- Batch up to eight excerpts, review numbered evidence and trace [E2:L3] citations. Sensitive patterns block incident previews.
- Run a five-arm synthetic pilot against loopback models, blind-grade papers and export paired results.
- Export and verify encrypted copies of snapshots with the optional cryptography package. Existing backups remain plaintext.
- Includes planned 2.2.1 and 2.3 work in one release. No schema bump. Finish active jobs before switching versions.

# 2.2.0 · Incident Council

- Optional Schema 6 incident journal with verified migration, linked meetings, hypotheses and per-item outcomes.
- Evidence replay checks both knowledge and capture times. Reviewers see no project memory during replay.
- Import UTF-8 excerpts and inspect their saved content hashes. Carry unchanged items forward and preserve retired IDs.
- Local-only incident sessions, independent first proposals and rotating peer review. Scripted demo available.
- Stop the service and run `synedria upgrade-cases` once. Keep the verified recovery point.

# 2.1.1 · Incident pilot

- Longer drafts, optional English responses, explicit memory budgets and owner-checked Studio follow-ups. See docs/COUNCIL.md.
- Optional local-only Studio provider guard. No SQLite migration. Finish or cancel existing jobs before upgrading because runtime snapshots are versioned.
- Offline five-case grading kit in docs/INCIDENT-PILOT.md. No real performance claims.
- Canonical install address in README and web sources. The published docs snapshot stays pinned until a separate deployment. Build from a committed checkout with `python3 scripts/build_site.py ../site`.
- docs/DECISION-v2.2.md is a proposal and does not enable structured incident records.

# 2.1.0 · Your Private AI Council

- Live turn updates, optional chat streaming, pauses and confirmed owner notes.
- Versioned decision journal with review dates and links to the original meeting.
- Three public bilingual cases, blind grading and an offline engineering suite.
- Drain all jobs before upgrading. Schema 5 is unchanged.

# Synedria · 2.0.0 setup preview

- New name, interactive setup, saved Studio preferences and isolated ~/.synedria root. The kairos launcher retains its old data root.

# 2.0.0 Community Edition

- GitHub preparation includes a staged-file check, optional hook, contributor templates and isolated launcher tests.
- New standalone Linux/macOS launcher, fresh setup and separate data root.
- Optional OpenAB and LINE. No account needed for local demo.
- Teams, prompt skills, provider protocol 1 and API v2 with Python examples.
- Candidate document import, approved search, verbatim quote audit and call metrics.
- Compatible import from trusted Schema 5 Vault snapshots. Separate restore rehearsal.
- Docker Compose demo and CI definitions. English and Traditional Chinese guides.

This is a source distribution for evaluation. Public beta, independent review, hosted CI, real account and Mac mini validation remain outstanding. A version label does not imply validation of every integration.
