# Hisaab multi-agent coordination

## User intent

Use multiple agents extensively to improve implementation and review quality. The coordinator remains responsible for integration, prioritization and honest verification. Agent 1's packet is the first major implementation assignment. Odia is a feasibility question only; no agent is authorized to switch or add languages in this phase.

## Before running several implementation agents

The current Git repository has no commits. First review and commit the existing scaffold on the coordinator branch. Do not let each agent independently claim/stage the shared untracked scaffold. Use an explicit reviewed source list, inspect the staged diff, ensure no `.env`, credentials, recordings, local databases, generated bundles or dependency directories are staged, run the baseline checks, then commit.

Do not treat `git diff --check` as a complete review of an untracked scaffold: untracked files do not appear in an ordinary diff. The coordinator must inspect the staged baseline.

After the baseline exists, create a branch/worktree for each implementation stream. A possible workspace-local location is the ignored `data/worktrees/agent1` tree; the coordinator should choose and record the actual paths. Each worktree gets its own `.venv`, editable install, `node_modules`, data directory and test ports. Do not share application databases, browser profiles or bearer tokens.

Do not change global Git trust settings or machine security policy to facilitate this. Use the existing environment's approval mechanism where needed. Filesystem permissions still apply to worktree and `.git` operations.

## Ownership map

| Role | Cohesive assignment | Owns | Dependency |
|---|---|---|---|
| Coordinator | Product scope, shared contracts, integration/review, live verification and deployment decisions | Main branch; summary docs; dependency/config integration; final acceptance | Reviews every stream |
| Agent 1 | Transaction safety, parsing, employer resolution, conversation, ledger validation and adversarial tests | NLU, ledger, conversation modules; main.py; schemas/config while reserved | Publishes a short contract first |
| Agent 2 | Phone UX, audio interaction/accessibility, installable PWA, statement PDF | Frontend; new PDF module/templates; focused UI/PDF tests | Read-only routes/ledger; propose endpoint patch for coordinator/Agent 1 to apply |
| Agent 3 | Speech reliability, privacy lifecycle, bounded evaluation and reproducible fixture infrastructure | Gnani/audio adapters; eval tools; retention service; focused provider/eval tests | Consumes agreed conversation/evidence interfaces; proposes main.py/config/schema changes |
| Review pass | Independent adversarial review of completed diff | Findings and minimal reproduction tests in its own branch | Starts after implementation milestone; author fixes findings |

These are proposed next assignments, not claims that Agents 2/3 have been launched or finished. With limited concurrency, run implementation streams selectively and use the spare slot for review. Do not add agents merely to fill slots.

## Shared-file rule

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
