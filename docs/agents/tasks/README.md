# Tasks (role `task-planner`)

Owned paths: `docs/agents/tasks/**` in the umbrella, and the task issues (label `agent-task`)
in every repository of the organisation.

The planner turns the roadmap in [docs/strategy.md §11](../../strategy.md#11-roadmap) into tasks
that one agent can finish in one PR, and that can run in parallel without conflicts.

## What makes a good task

- **One role, one area, one repository.** The owned paths belong to one role and one repository
  (see [../README.md](../README.md#repositories)). A feature across repositories becomes either
  one task per repository with dependencies between them, or one `cross-repo` task in the
  umbrella that names every repository and the merge order.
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

- GitHub issues with the label `agent-task` and a `role:*` label, in the repository where the
  work happens; tasks of a product milestone and `cross-repo` tasks in the umbrella
  ([../README.md](../README.md#repositories), "Where issues live"). The issue names the
  repository, the owned paths (relative to that repository's root), dependencies (as
  `jouleon/<repo>#<n>`) and acceptance criteria.
- Tasks that need more than an issue get a spec file `docs/agents/tasks/<id>.md` in the
  umbrella, copied from [TEMPLATE.md](TEMPLATE.md).
- [backlog.md](backlog.md) is the index of the phases 1–4 (before the split); it is no longer
  extended.
- Claims happen through branches and the label `status:in-progress`, not edits (see the lifecycle in
  [../README.md](../README.md#task-lifecycle)).

## Planning routine

1. Read open PRs and branches `agent/*` in all repositories to see what is in progress
   (the organisation Project "Jouleon Roadmap" lists them together).
2. Close done task issues; add follow-ups from "Requests to other areas" and "Follow-up" sections
   of merged PRs as issues in the repository that owns the work.
3. Keep at least one ready, parallel-safe task per active role.
4. Open questions for Lukas go into the planning PR description, not into task files.
