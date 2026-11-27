---
id: P1-CORE-00
title: Short imperative title
role: core-solver            # core-solver | fem2d | library-io | interfaces | flutter-app | test-engineer | physics-verifier | integrator
paths:                       # the only paths this task may change
  - crates/jouleon-core/src/topology/half_bridge.rs
depends_on: []               # task ids that must be merged first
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
3. `scripts/check.sh` passes.

## Notes for the verifier

Which limits, invariants or literature values to check.
