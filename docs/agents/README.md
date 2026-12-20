# Multi-agent workflow

Jouleon is built by several coding agents working in parallel, each on one task in one area,
plus independent test and verification agents. This page defines the roles, who owns which
paths, how a task moves from backlog to merge, and how agents avoid stepping on each other.

Rules that apply to everyone are in the root [AGENTS.md](../../AGENTS.md).

## Roles

Each role has a Claude Code subagent definition in [`.claude/agents/`](../../.claude/agents/)
and an instruction document. Other agent tools can use the same documents as their prompt.

| Role | Kind | Owns (may edit) | Instructions |
|------|------|-----------------|--------------|
| `task-planner` | planning | `docs/agents/tasks/**` | [tasks/README.md](tasks/README.md) |
| `core-solver` | implementation | repo [jouleon-core](https://github.com/jouleon/jouleon-core) (since R3, #322) | [implementation/core.md](implementation/core.md) |
| `fem2d` | implementation | repo [jouleon-fem2d](https://github.com/jouleon/jouleon-fem2d) | [implementation/fem2d.md](implementation/fem2d.md) |
| `library-io` | implementation | repos [jouleon-library](https://github.com/jouleon/jouleon-library), [jouleon-io](https://github.com/jouleon/jouleon-io) | [implementation/library-io.md](implementation/library-io.md) |
| `interfaces` | implementation | repos [jouleon-ai](https://github.com/jouleon/jouleon-ai), [jouleon-mcp](https://github.com/jouleon/jouleon-mcp), [jouleon-python](https://github.com/jouleon/jouleon-python), `crates/jouleon-cli/**` | [implementation/interfaces.md](implementation/interfaces.md) |
| `flutter-app` | implementation | repo jouleon-app: `app/**`, `jouleon-ffi/**` | [implementation/app.md](implementation/app.md) |
| `test-engineer` | verification | `crates/*/tests/**`, `#[cfg(test)]` modules, `tests/**` | [verification/testing.md](verification/testing.md) |
| `physics-verifier` | verification | `tests/reference/**`, `tests/oracle/**` (read-only elsewhere) | [verification/physics-validation.md](verification/physics-validation.md) |
| `integrator` | verification + gate | contract files (see AGENTS.md), `.github/**`, `scripts/**` | [verification/review-checklist.md](verification/review-checklist.md), [verification/ci-gates.md](verification/ci-gates.md) |

Implementation agents write tests for their own code too. The verification roles add an
independent second view: they write tests from the specification and the physics, not from the
implementation, and they review every physics PR.

```
                 ┌──────────────┐
                 │ task-planner │  splits roadmap phases into tasks with owned paths
                 └──────┬───────┘
         ┌──────────────┼───────────────┬──────────────┬──────────────┐
   ┌─────▼─────┐  ┌─────▼────┐   ┌──────▼─────┐  ┌─────▼──────┐  ┌────▼────────┐
   │core-solver│  │  fem2d   │   │ library-io │  │ interfaces │  │ flutter-app │   (parallel)
   └─────┬─────┘  └─────┬────┘   └──────┬─────┘  └─────┬──────┘  └────┬────────┘
         └──────────────┴───────┬───────┴──────────────┴──────────────┘
                     ┌──────────▼──────────┐
                     │ test-engineer       │  independent tests from the spec
                     │ physics-verifier    │  reference cases, physics review
                     └──────────┬──────────┘
                         ┌──────▼─────┐
                         │ integrator │  CI gates, contract files, merge order
                         └────────────┘
```

## Dependency direction

Crates only depend downwards. An agent never adds an upward dependency.

```
app (Dart) ─▶ jouleon-ffi ───────────────┐
jouleon-cli ─▶ jouleon-mcp ─▶ jouleon-ai ┤   (top: translate and present, no physics)
jouleon-py ──────────────────────────────┤
                                         ▼
        jouleon-io · jouleon-library · jouleon-fem2d (planned)
                                         │
                                         ▼
                                   jouleon-core     (no I/O; models and solvers)
```

`jouleon-fem2d` may use `jouleon-core` (error type, sparse solver, units), never the reverse.
Field results reach the loss and thermal models as plain data tables (R_ac(f), L, C matrix),
passed in by the caller.

Consequence for parallel work: a task in a lower crate can break a higher crate. The lower task
must keep the workspace building (`cargo build` at the root) and fix call sites it breaks, or
make its change additive.

## Task lifecycle

1. **Backlog.** Tasks are listed in [tasks/backlog.md](tasks/backlog.md). Each has an id,
   role, owned paths, dependencies and acceptance criteria. Larger tasks get their own spec file
   `docs/agents/tasks/<id>.md` from the template.
2. **Claim.** An agent claims a task by pushing a branch `agent/<task-id>-<slug>` and opening a
   *draft* PR titled `[<task-id>] <title>`. The open draft PR is the lock; nobody else starts the
   same task. Do not edit the backlog to claim (that causes merge conflicts).
3. **Implement.** Only inside the owned paths. If you need a change outside them, stop and write
   it under "Requests to other areas" in the PR; the planner creates a task for it.
4. **Self-check.** `scripts/check.sh` passes. Unit tests and at least one verification test exist.
5. **Verify.** Mark the PR ready. For tasks that touch physics, the `physics-verifier` reviews
   with [verification/review-checklist.md](verification/review-checklist.md) and adds reference
   cases; the `test-engineer` adds independent tests where the acceptance criteria are not yet
   covered. Findings go back to the implementer as PR review comments.
6. **Integrate.** The `integrator` checks CI, contract files and merge order, then Lukas merges.
7. **Done.** The planner marks the task done in the backlog in its next planning PR.

## Running agents in parallel

- One git worktree per agent, so builds and branches don't interfere:
  `git worktree add ../jouleon-<task-id> -b agent/<task-id>-<slug> origin/main`.
  Each worktree has its own `target/`; set `CARGO_TARGET_DIR` to a shared folder only if disk
  space is tight (builds then serialize on the lock).
- Start only tasks whose dependencies are merged, or which are marked `parallel-safe` against the
  tasks already running (disjoint paths, no contract file).
- In Claude Code: start a session in the worktree and say "Work on task P1-CORE-02 as the
  core-solver agent". The main session can also delegate with the subagents in `.claude/agents/`.
- Rebase often (`git fetch && git rebase origin/main`). On a `Cargo.lock` conflict, take main's
  version and run `cargo build` to regenerate.

## Commit trailer

Every commit names who implemented it, so that a later review can relate quality to the model
and effort that produced it (rule since v2.3.0, V23-INT-01). The last lines of each commit
message are trailers in `git interpret-trailers` form; `Implemented-by` comes first:

```text
Add the DAB operating point and its mode-1 losses

Implemented-by: Claude Opus 5.5 (effort: high)
Co-Authored-By: ...
```

- Format: `Implemented-by: Claude <model> (effort: <level>)`, with the model name as the task
  or issue states it (e.g. `Claude Opus 5.5`, `Claude Sonnet 5.5`, `Claude Haiku 5.5`) and the
  effort level of the session (`low`, `medium`, `high`, `xhigh`, `max`). A commit written by a
  person uses `Implemented-by: <name> (human)`.
- One trailer per commit; a commit squashed from work of several sessions lists one trailer per
  model and effort.
- The trailer is the only place in the commit message that names the model.
- The integrator checks the trailers of every commit of a PR before reporting it ready
  (`git log --format='%(trailers:key=Implemented-by)' origin/main..HEAD` shows one line per
  commit).

## Communication between agents

Agents don't share memory. Everything that another agent needs goes into the repository or the PR:

- design decisions that outlive a task → the crate's `AGENTS.md` (owned area) or a request to the
  integrator for `docs/`,
- open questions for Lukas → PR description, section "Questions",
- a found bug in another area → a failing test with `#[ignore = "bug: <task-id or issue>"]` in the
  verification PR plus a backlog entry; the owning implementer removes the `ignore` when fixing it.
