# Multi-agent workflow

Jouleon is built by several coding agents working in parallel, each on one task in one area,
plus independent test and verification agents. This page defines the roles, who owns which
paths, how a task moves from backlog to merge, and how agents avoid stepping on each other.

Rules that apply to everyone are in the root [AGENTS.md](../../AGENTS.md). Since milestone
v3.0.0 (multi-repo split R0–R6, #319–#325) Jouleon lives in several repositories of the
organisation [jouleon](https://github.com/jouleon); this page and the rest of `docs/agents/`
apply to all of them.

## Repositories

| Repository | Crates and content | Role | Gate |
|------------|--------------------|------|------|
| [jouleon](https://github.com/jouleon/jouleon) (umbrella) | `jouleon-cli`, reference cases `tests/reference/`, oracles, examples, benchmarks, docs, roadmap, wiki source, release pipeline, the pins of all others | integrator, physics-verifier, `interfaces` for `jouleon-cli` | `scripts/check.sh` |
| [jouleon-core](https://github.com/jouleon/jouleon-core) | `jouleon-core` | `core-solver` | `scripts/check.sh` |
| [jouleon-fem2d](https://github.com/jouleon/jouleon-fem2d) | `jouleon-fem2d` | `fem2d` | `scripts/check.sh` |
| [jouleon-library](https://github.com/jouleon/jouleon-library) | `jouleon-library` | `library-io` | `scripts/check.sh` |
| [jouleon-io](https://github.com/jouleon/jouleon-io) | `jouleon-io`, `jouleon-surrogate`, `jouleon-sketch` | `library-io` | `scripts/check.sh` |
| [jouleon-vcs](https://github.com/jouleon/jouleon-vcs) | `jouleon-vcs`: Git workspaces (sync, merge by meaning, branches, tags; layer 2, on io and library) | `interfaces` | `scripts/check.sh` |
| [jouleon-ai](https://github.com/jouleon/jouleon-ai) | `jouleon-ai`, `jouleon-llm` | `interfaces` | `scripts/check.sh` |
| [jouleon-mcp](https://github.com/jouleon/jouleon-mcp) | `jouleon-mcp` | `interfaces` | `scripts/check.sh` |
| [jouleon-python](https://github.com/jouleon/jouleon-python) | `jouleon-py` (PyO3) and the Python examples | `interfaces` | `scripts/check.sh` (needs Python 3.15) |
| [jouleon-app](https://github.com/jouleon/jouleon-app) | Flutter app `app/`, bridge `jouleon-ffi/`, user guide, packaging | `flutter-app` | `scripts/check.sh` (`--mobile`, `--wasm`) |
| [jouleon-ci](https://github.com/jouleon/jouleon-ci), [.github](https://github.com/jouleon/.github) | reusable workflows, repo settings and labels scripts; organisation templates | integrator | – |

Every repository has a short `AGENTS.md` with the rules of its area that links back here, and a
`CLAUDE.md` that loads it. Paths in task specs and PRs are relative to the root of the
repository named in the task (`src/topology/buck.rs` in jouleon-core, not
`crates/jouleon-core/src/...`; the `crates/` paths in older issues and in
[tasks/backlog.md](tasks/backlog.md) are from before the split).

**Where issues live.**

- A task or bug that one area can solve: an issue in that area's repository (labels
  `agent-task`, `role:*`). The PR closes it there.
- Tasks of a product milestone (milestones live in the umbrella, e.g. v3.0.0) and tasks across
  repositories: an issue in the umbrella with the label `cross-repo` where it applies; the PRs in
  the other repositories link it as `jouleon/jouleon#<n>`.
- User reports (the app's "Report on GitHub" button, the issue form) arrive in the umbrella.
  Triage moves a report whose cause is in one area to that repository (*Transfer issue* in the
  issue's sidebar, or `gh issue transfer <n> jouleon/<repo>`); labels and the milestone come
  along only where the target repository has ones with the same name, so a task of a product
  milestone stays in the umbrella.
- The organisation Project "Jouleon Roadmap" lists the issues of all repositories.

## Roles

Each role has a Claude Code subagent definition in [`.claude/agents/`](../../.claude/agents/)
and an instruction document. Other agent tools can use the same documents as their prompt.

| Role | Kind | Owns (may edit) | Instructions |
|------|------|-----------------|--------------|
| `task-planner` | planning | `docs/agents/tasks/**`; task issues in every repository | [tasks/README.md](tasks/README.md) |
| `core-solver` | implementation | repo [jouleon-core](https://github.com/jouleon/jouleon-core) (since R3, #322) | [implementation/core.md](implementation/core.md) |
| `fem2d` | implementation | repo [jouleon-fem2d](https://github.com/jouleon/jouleon-fem2d) | [implementation/fem2d.md](implementation/fem2d.md) |
| `library-io` | implementation | repos [jouleon-library](https://github.com/jouleon/jouleon-library), [jouleon-io](https://github.com/jouleon/jouleon-io) | [implementation/library-io.md](implementation/library-io.md) |
| `interfaces` | implementation | repos [jouleon-ai](https://github.com/jouleon/jouleon-ai), [jouleon-vcs](https://github.com/jouleon/jouleon-vcs), [jouleon-mcp](https://github.com/jouleon/jouleon-mcp), [jouleon-python](https://github.com/jouleon/jouleon-python); `crates/jouleon-cli/**` in the umbrella | [implementation/interfaces.md](implementation/interfaces.md) |
| `flutter-app` | implementation | repo jouleon-app: `app/**`, `jouleon-ffi/**` | [implementation/app.md](implementation/app.md) |
| `test-engineer` | verification | `tests/**` (except `tests/shared/**`) and `#[cfg(test)]` modules in every repository; `app/test/**` in jouleon-app; `crates/jouleon-cli/tests/**` and `tests/**` in the umbrella except the reference cases | [verification/testing.md](verification/testing.md) |
| `physics-verifier` | verification | `tests/reference/**`, `tests/oracle/**` in the umbrella, and the copies of them below `tests/shared/` in the building blocks (read-only elsewhere) | [verification/physics-validation.md](verification/physics-validation.md) |
| `integrator` | verification + gate | contract files (see AGENTS.md), `.github/**` and `scripts/**` of every repository, the pins in the umbrella's `Cargo.toml`, the repos jouleon-ci and .github | [verification/review-checklist.md](verification/review-checklist.md), [verification/ci-gates.md](verification/ci-gates.md) |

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

Crates only depend downwards. An agent never adds an upward dependency. Each arrow below
crosses a repository boundary: the upper repository pins a Git tag of the lower one in its
`Cargo.toml` (`git` + `tag` + `version`), never a branch or a path.

```
app (Dart) ─▶ jouleon-ffi ───────────────┐
jouleon-cli ─▶ jouleon-mcp ─▶ jouleon-ai ┤   (top: translate and present, no physics)
jouleon-py ──────────────────────────────┤
                                         ▼
                                    jouleon-vcs     (Git workspaces; ffi, ai and cli use it)
                                         │
                                         ▼
        jouleon-io · jouleon-library · jouleon-fem2d
                                         │
                                         ▼
                                   jouleon-core     (no I/O; models and solvers)
```

`jouleon-fem2d` may use `jouleon-core` (error type, sparse solver, units), never the reverse.
Field results reach the loss and thermal models as plain data tables (R_ac(f), L, C matrix),
passed in by the caller.

Consequence: a change in a lower repository reaches the upper ones only through a new tag and a
bump of every pin above it. Keep lower changes additive (a minor version) where you can; a
breaking change needs an API-change task and a major version (release-plz runs
cargo-semver-checks), and the same task fixes the call sites in every repository above
(a cross-repo task, below).

## Task lifecycle

1. **Backlog.** Tasks are GitHub issues with the label `agent-task` in the repository where the
   work happens (see "Where issues live"). Each names its id, role, repository, owned paths,
   dependencies and acceptance criteria. Larger tasks get a spec file
   `docs/agents/tasks/<id>.md` in the umbrella from the template.
   [tasks/backlog.md](tasks/backlog.md) is the index of the phases 1–4 and is no longer extended.
2. **Claim.** An agent claims a task by pushing a branch `agent/<task-id>-<slug>` in the task's
   repository and setting the issue's label to `status:in-progress`. The branch is the lock;
   nobody else starts the same task. There is no pull request yet.
3. **Implement.** Only inside the owned paths. If you need a change outside them, stop and note
   it for "Requests to other areas" of the PR; the planner creates a task for it.
4. **Self-check.** `scripts/check.sh` of that repository passes (each repository has its own).
   Unit tests and at least one verification test exist. Everything is committed.
5. **Fable review, then the pull request.** A Claude Fable model (Claude Opus when Fable is not available) reviews the committed branch,
   the findings are fixed in commits of their own, and only then the PR
   `[<task-id>] <title>` is created ([Fable review](#fable-review)).
6. **Verify.** For tasks that touch physics, the `physics-verifier` reviews
   with [verification/review-checklist.md](verification/review-checklist.md) and adds reference
   cases; the `test-engineer` adds independent tests where the acceptance criteria are not yet
   covered. Findings go back to the implementer as PR review comments.
7. **Integrate.** The `integrator` checks CI, contract files and merge order, then Lukas merges
   (merge commit, no squash).
8. **Release and pin.** In a building block repository release-plz then opens a release PR
   (version bump by SemVer, `CHANGELOG.md`); its merge sets the tag `vX.Y.Z`. In jouleon-app
   the version is the product version and `tag.yml` tags it. The new tag reaches the umbrella
   through the bump PR of `bump.yml` (and the repositories above, see "Cross-repo tasks").
9. **Done.** The PR closes the issue.

## Single-repo tasks

The normal case: physics in core or fem2d, library data, a tool, a screen of the app.

1. Clone or update the task's repository only (`git clone https://github.com/jouleon/<repo>`).
   It builds on its own: the lower building blocks come from their pinned tags, and test data
   from other repositories is a copy below `tests/shared/`.
2. Read its `AGENTS.md`, this page and the area instructions linked from it.
3. Branch, implement, run `scripts/check.sh` there, open the PR there with the organisation's PR
   template (it comes from [jouleon/.github](https://github.com/jouleon/.github)).
4. If a copy below `tests/shared/` has to change, the source in the umbrella (or in jouleon-io)
   changes first, the copy follows with `scripts/test-data.sh --sync`: that makes it a
   cross-repo task. Never edit a copy alone.
5. After the merge: merge the release PR of release-plz when Lukas wants the change in the
   product, then the umbrella's bump PR (`bump/building-blocks`; start its CI with the label
   `ci:full`). For a lower building block every repository above it needs the new tag first
   (next section).

## Cross-repo tasks

A change that touches several repositories, e.g. a new core model with its tool, its app
screen and a reference case.

1. **Issue** in the umbrella with the label `cross-repo`, listing the repositories and the order.
2. **Workspace:** in a checkout of the umbrella, `scripts/workspace.sh` clones the other
   repositories next to it (`../jouleon-core`, …) and writes a `[patch]` block into
   `.cargo/config.toml` here and in every clone, so that everything builds from the local
   checkouts. Use the same branch name `agent/<task-id>-<slug>` in every repository involved.
3. **Check:** `scripts/check-all.sh` runs `scripts/check.sh` of every repository, the shared
   test data check of the clones and the umbrella's gate, all against the local checkouts.
4. **Before committing** `Cargo.toml` or `Cargo.lock` anywhere: `scripts/workspace.sh --off`
   (removes the `[patch]` blocks; a lock file written while they are active has no Git source
   for the patched crates: `git checkout Cargo.lock` or `cargo update -p <crate>` restores it,
   and `scripts/pins.sh check-lock` in the umbrella's CI rejects it).
5. **PRs:** one per repository, each with the label `cross-repo` and links to the others. An
   upper PR may point to the lower branch with `rev = "<sha>"` while it waits, never to a path.
6. **Merge bottom-up, in layers:** core → library, fem2d → io → vcs → ai → mcp, python, app →
   umbrella. After each merge the lower repository releases (release-plz PR, tag), and the next
   layer switches its pin to that tag (`tag` and `version`, `cargo update -p <crate>`) before
   its own merge.
7. **Every repository above a new tag needs a new pin, even without code changes.** Cargo treats
   each Git tag as a source of its own, so if jouleon-io still pins jouleon-core v3.0.0 while the
   umbrella pins v3.1.0, the build links two different jouleon-core crates, and a `[patch]`
   cannot merge them. So a new core tag means a pin bump (and then a release) in library, fem2d,
   io, vcs, ai, mcp, python and app, layer by layer, before the umbrella's bump PR can go green.
   `scripts/pins.sh check-lock` (part of the umbrella's `scripts/check.sh` and CI) fails when a
   building block reaches the umbrella twice; `cargo tree -i <crate>` shows who pins which tag.
8. **Release:** the umbrella's release notes carry the compatibility table of the pins
   (`scripts/pins.sh table`, [docs/releasing.md](../releasing.md)).


## Running agents in parallel

- Agents on different repositories don't interfere. Two agents on the same repository each use
  a git worktree of it: `git worktree add ../<repo>-<task-id> -b agent/<task-id>-<slug> origin/main`.
  Cross-repo tasks need the side-by-side layout of `scripts/workspace.sh`, so run at most one
  of them per folder tree; a second one uses its own parent folder (clone the umbrella there).
  Each checkout has its own `target/`; set `CARGO_TARGET_DIR` to a shared folder only if disk
  space is tight (builds then serialize on the lock).
- Start only tasks whose dependencies are merged, or which are marked `parallel-safe` against the
  tasks already running (disjoint paths, no contract file).
- In Claude Code: start a session in the task's repository and say "Work on issue #12 as the
  core-solver agent". The subagent definitions in `.claude/agents/` live in the umbrella; a
  session started in the umbrella can delegate with them (after `scripts/workspace.sh`, the
  other repositories are next to it).
- Rebase often (`git fetch && git rebase origin/main`). On a `Cargo.lock` conflict, take main's
  version and run `cargo build` to regenerate.

## Fable review

Every pull request is reviewed by a Claude Fable model before it is created (rule by Lukas since
2026-12-23, all repositories). The implementation itself is not done with Fable.

When Fable is not available, for example without usage credits, a Claude Opus model does the review in its place
(rule by Lukas since 2026-12-29). The reviewer is a separate agent, never the implementing session itself, and the PR says which
model reviewed. Everything below stays the same.

1. The implementation is finished, `scripts/check.sh` passes and all of it is committed.
2. The reviewer reads the diff `origin/main...HEAD` of the branch, for a cross-repo task the diffs of
   all repositories together: errors, lost data, wrong units, missing tests, broken rules of
   `AGENTS.md`. The reviewer gets the task and the code, not the implementer's own judgement.
3. Each finding is fixed in a commit of its own after the implementation (subject
   `Fix review finding: <what>`), with a test where one can show the error. No amend, no squash
   and no rebase that folds these commits into others: they document what the review found.
4. Findings that are not fixed get a reason. Then the PR is created; its section "Fable review"
   lists the findings with their commits, or says that there were none.

Pull requests that only a bot writes (release-plz, Dependabot, `bump.yml`) are exempt. The physics
review by the `physics-verifier` is a separate step and stays.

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

- design decisions that outlive a task → the repository's `AGENTS.md` (owned area) or a request
  to the integrator for `docs/` in the umbrella,
- open questions for Lukas → PR description, section "Questions",
- a found bug in another area → an issue in that area's repository, and a failing test with
  `#[ignore = "bug: <repo>#<issue>"]` in the verification PR if it can live in your repository;
  the owning implementer removes the `ignore` when fixing it.
