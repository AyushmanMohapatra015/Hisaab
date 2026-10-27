# Agent 2 workspace is prepared

Open this directory in the filesystem-capable frontend agent:

`D:\Gnani.ai_Project\data\worktrees\agent2`

It is a Git worktree on `agent2/frontend-experience`, starting at coordinator
commit `f041dde`. It has its own source files and shares Git object storage,
not working files, with the main project. This is isolation from accidental
edits, not a security sandbox: obey the assigned path boundary.

Read `docs/agents/AGENT2_PACKET.md` and `frontend/AGENTS.md` in that checkout.
Also read `docs/agents/agent2/ART_DIRECTION.md` in full: it contains the user's
specific revised minimal/animated/3D design direction and acceptance checklist.
Those instruction copies were provided by the coordinator after worktree
creation; they may appear as pre-existing untracked files. Do not discard them
or claim them as original implementation. Your reports belong in this directory.

Create dependencies inside this checkout only. Setup commands, run from its
root (and subject to your tool's normal permissions):

```powershell
Get-Location
git rev-parse --show-toplevel
git branch --show-current
git status --short
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e './backend[dev]'
npm --prefix frontend ci
```

If Git reports dubious ownership, use `git -c
safe.directory=D:/Gnani.ai_Project/data/worktrees/agent2 ...` for your command.
Do not add a wildcard global exception.

Dependencies and test servers have not been installed/started for you.
Before starting dev/browser servers, implement the packet's isolated port and
data overrides in frontend config. Coordinator ports 8000/8001 are reserved;
your ports are 5174/8110/8111. Never kill unrelated processes to free a port.

Public deployment, provider calls, backend modifications and main-branch merges
are outside this assignment. The coordinator will review your handoff first.
