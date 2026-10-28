# Hisaab multi-agent coordination

## User intent

Use multiple agents extensively to improve implementation and review quality. The coordinator remains responsible for integration, prioritization and honest verification. Agent 1's packet is the first major implementation assignment. Odia is a feasibility question only; no agent is authorized to switch or add languages in this phase.

## Before running several implementation agents

The coordinator branch is `main`, committed through `30b16ad` (including G1 and privacy lifecycle). Corrected Part 1 employer resolution and consent are locally integrated/tested; the refreshed Part 2 packet includes that source. Preserve these and unrelated task documents. Use explicit source paths, inspect staged diffs and keep credentials, recordings, databases, generated bundles and dependency directories out of commits.

Do not treat `git diff --check` as a complete review of an untracked scaffold: untracked files do not appear in an ordinary diff. The coordinator must inspect the staged baseline.

Create a branch/worktree for each external implementation stream. Each worktree gets its own `.venv`, editable install, `node_modules`, data directory and test ports. Do not share application databases, browser profiles or bearer tokens. Coordinator-directed agents editing the primary checkout must have disjoint, explicit file ownership.

Do not change global Git trust settings or machine security policy to facilitate this. Use the existing environment's approval mechanism where needed. Filesystem permissions still apply to worktree and `.git` operations.

## Ownership map

Workflow preference (2026-10-28): external web Agent 1 receives substantial,
sequential implementation packets. This workspace primarily reviews, corrects,
integrates and verifies its responses. The user permits at most one additional
internal subagent alongside the coordinator, for at most two concurrent tasks.
Use it only when useful; do not fan out beyond that limit.
The Part 1 NLU/ledger/regression agents produced saved, verified changes; the
final independent-review attempt hit a usage limit without completing a review.

| Role | Cohesive assignment | Owns | Dependency |
|---|---|---|---|
| Coordinator | Product scope, shared contracts, integration/review, live verification and deployment decisions | Main branch; summary docs; dependency/config integration; final acceptance | Reviews every stream |
| Agent 1 | Transaction safety, parsing, employer resolution, conversation, ledger validation and adversarial tests | NLU, ledger, conversation modules; main.py; schemas/config while reserved | Publishes a short contract first |
| Agent 2 | Animated public landing page, phone UX, audio interaction/accessibility and installable PWA | Frontend; focused browser/UI tests; own handoff docs | Read-only backend/ledger; see AGENT2_PACKET.md; PDF remains coordinator-owned |
| Agent 3 | Speech reliability, privacy lifecycle, bounded evaluation and reproducible fixture infrastructure | Gnani/audio adapters; eval tools; retention service; focused provider/eval tests | Consumes agreed conversation/evidence interfaces; proposes main.py/config/schema changes |
| Review pass | Independent adversarial review of completed diff | Findings and minimal reproduction tests in its own branch | Starts after implementation milestone; author fixes findings |

Agent 2's external implementation is complete and has been reviewed/integrated locally. Agent 3 remains a proposed assignment. Run implementation streams selectively and use a spare slot for review.

Agent 2 integration update: its dedicated worktree remains at
`D:/Gnani.ai_Project/data/worktrees/agent2`, branch
`agent2/frontend-experience`, base `f041dde`, actual final tip `dd061de`. Frontend
changes were integrated into main's working tree without replacing the newer
backend. See `docs/changes/frontend-integration.md` for review fixes and actual
checks. Its assignment remains in `AGENT2_PACKET.md`; reserved external-agent
ports are 5174/8110/8111, while coordinator ports stay 5173/8000/8001.

## Shared-file rule

Next major external assignment after financial-safety Part 2: statements Part A
(`AGENT1_STATEMENTS_PART_A.md`: snapshot, Hindi renderer and private delivery),
then Part B (`AGENT1_STATEMENTS_PART_B.md`: worker download/share and release
checks). `scripts/prepare_agent1_statements.py` creates one-file previews under
ignored `Agent1/Statements`. Refresh from accepted source at each handoff;
the preview is not permission to assume financial safety or PDF code exists.

External web Agent 1 Round 2 is split into `AGENT1_ROUND2_PART1.md` (employer
resolution/identity conversation) and `AGENT1_ROUND2_PART2.md` (staged G3/G6).
Generate one-file snapshots with `scripts/prepare_agent1_round2.py`; Part 1 is now
accepted and the next upload is `Agent1/Round2/PART2_UPLOAD.md`. The external agent returns code/test proposals
and cannot execute them. After accepting/verifying Part 1, refresh Part 2 using
`--part2-ready`. A prior AI response is not an accepted implementation baseline.
Keep acknowledgement recordings distinct from G1's numeric clarification replay.

Only one agent owns a mutable shared file at a time. Other agents send a concrete patch or interface request to the owner/coordinator. Never allow competing edits of `main.py`, `config.py`, models, dependencies, Docker or central STATUS files in a shared directory. Separate worktrees prevent physical overwrite but do not eliminate semantic integration conflicts.

Agents use `docs/agents/agentN/` for plans, contracts, test results and handoffs. The coordinator merges accurate summaries into `docs/STATUS.md`, `docs/DECISIONS.md`, README and the API findings document. No concurrent broad formatter sweeps across another agent's files.

## Review gates

1. **Baseline:** recorded commit, existing test/build results, local mock defaults intact.
2. **Contract:** state/response/evidence interfaces published; ownership acknowledged by affected agents.
3. **Milestone:** focused tests and reviewable commits, with no live calls or data claims hidden in mocks.
4. **Independent review:** reproduce financial, privacy and concurrency failure cases; identify severity and exact trigger.
5. **Integration:** coordinator applies one stream at a time, resolves conflicts deliberately, then runs combined backend/browser/build checks.
6. **Release verification:** real consented recordings, provider API checks, phone/4G, PDF shaping and deployment checks. Offline test counts cannot substitute for these.

No agent deploys publicly, changes language scope, buys compute, spends provider credits, posts publicly or submits the challenge as part of these offline assignments. Live probes require a separate explicit bounded assignment with available credentials and budget.

## What the human should provide

- Give Agent 1 the repository/worktree and the complete `AGENT1_PACKET.md`; start it with the short launch prompt below.
- Keep this coordinator conversation as the integration thread. Bring back Agent 1's handoff, branch/commits and verification report rather than only an assertion that it is done.
- Prepare the actual human bottlenecks: registration/credit dashboard, server-side credentials, ten initial synthetic wage recordings, Hindi reviewers and phone access. Never paste a key into an agent packet or committed document.
- If Odia becomes a product decision later, first obtain confirmation and real sample quality for both speech directions. Do not ask agents to translate UI as a substitute for speech feasibility.

## Agent 1 launch prompt

> Work on Hisaab as Agent 1. Read AGENTS.md and docs/agents/AGENT1_PACKET.md in full, then implement that packet in your assigned branch/worktree. First verify the checkout/baseline and publish the small interface contract; then proceed through implementation and adversarial tests without stopping at a plan. Keep GNANI_MOCK=1, no live calls, no Odia or Evon changes, and respect the packet's file ownership. Return docs/agents/agent1/HANDOFF.md with actual verification results and reviewable commits. Do not merge into the coordinator branch or deploy.
