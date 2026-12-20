---
id: P1-CORE-00
title: Short imperative title
role: core-solver            # core-solver | fem2d | library-io | interfaces | flutter-app | test-engineer | physics-verifier | integrator
repo: jouleon-core            # the repository of the work; several (with cross-repo: true) for a cross-repo task
cross-repo: false            # true: same branch in every repo, label cross-repo, merge bottom-up (docs/agents/README.md)
paths:                       # the only paths this task may change, relative to the repo root
  - src/topology/half_bridge.rs
depends_on: []               # task ids or issues (jouleon/<repo>#<n>) that must be merged first
parallel_safe_with: []       # optional: tasks known to touch disjoint paths
---

# <id>: <title>

## Goal

One paragraph: what the user or another area gets when this is done.

## Background

Links to strategy sections, papers, datasheets, earlier PRs.

## Scope

- In: ...
- Out (explicitly not part of this task): ...

## Interface

Public types/functions/tool names to add or change, with units.

## Acceptance criteria

1. ... (checkable, with numbers and tolerance)
2. Verification: reference case `tests/reference/<area>/<name>` active and passing.
3. `scripts/check.sh` of the repository passes (`scripts/check-all.sh` in the umbrella for a
   cross-repo task).

## Notes for the verifier

Which limits, invariants or literature values to check.
