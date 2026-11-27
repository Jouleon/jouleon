# Tasks (role `task-planner`)

Owned paths: `docs/agents/tasks/**`.

The planner turns the roadmap in [docs/strategy.md §11](../../strategy.md#11-roadmap) into tasks
that one agent can finish in one PR, and that can run in parallel without conflicts.

## What makes a good task

- **One role, one area.** The owned paths belong to one role (see [../README.md](../README.md)).
- **Small.** One PR, reviewable in under an hour: roughly ≤ 800 changed lines including tests.
- **Testable.** Acceptance criteria are concrete and checkable ("loss equals closed form within
  1e-9", not "losses are correct"). At least one criterion is a physics verification for model work.
- **Explicit dependencies.** List the task ids that must be merged first. Tasks with disjoint paths
  and no dependency are `parallel-safe` with each other.
- **Contract changes separated.** A change to a contract file (AGENTS.md list) is its own task, or
  explicitly named in `paths`.

## Task id

`P<phase>-<AREA>-<nn>`, area one of `CORE`, `FEM`, `LIB`, `IO`, `AI`, `MCP`, `CLI`, `PY`, `APP`,
`VER` (verification), `INT` (integration/CI). Example `P1-CORE-02`.

## Where tasks live

- [backlog.md](backlog.md): the index of all tasks (one table row each) with status.
- Tasks that need more than a table row get a spec file `docs/agents/tasks/<id>.md`, copied from
  [TEMPLATE.md](TEMPLATE.md).
- The planner is the only role that edits these files. Claims happen through draft PRs, not edits
  (see the lifecycle in [../README.md](../README.md#task-lifecycle)).

## Planning routine

1. Read open PRs and branches `agent/*` to see what is in progress.
2. Mark merged tasks `done` in the backlog; add follow-ups from "Requests to other areas" and
   "Follow-up" sections of merged PRs.
3. Keep at least one ready, parallel-safe task per active role.
4. Open questions for Lukas go into the planning PR description, not into task files.
