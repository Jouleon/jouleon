# Strategy: Split Jouleon into several repositories of its own GitHub organisation `jouleon`

As of 2026-12-12, updated 2026-12-19 (all new repos public, own organisation `jouleon`). Order from Lukas (2026-12-12): turn Jouleon into a GitHub organisation, keep
the core, MCP, user interface and so on as separate repositories with their own Cargo packages,
and have one final repository that ties everything together. Lukas (2026-12-19): create a **new
organisation `jouleon`** and open all new repos there (replaces the decision of 2026-12-12 for the
existing organisation Rievadt). Milestone
**v3.0.0 – Split into several repositories and Git support** (see [roadmap.md](../roadmap.md)); like all
milestones after v2.13.0, it starts only when Lukas triggers it. The split is a major release
because the way packages are obtained and their structure change (Lukas, 2026-12-12). The Apple
apps (formerly v3.0.0, on hold) are now called v4.0.0; the current state on `main` is 2.17.1.

This document is the plan. It does not change any code, CI or repositories yet.

## Summary

- New **organisation `jouleon`** (github.com/jouleon) with **ten repositories**: nine building blocks (including `jouleon-vcs` for the Git support)
  (`jouleon-*`, named like their main crate) and one **umbrella repo `jouleon`**. Only Jouleon
  lives there, so organisation-wide templates, labels and rulesets apply without filters.
- The current repo `lki1354/Jouleon` is **transferred into the organisation (`jouleon/jouleon`)
  and stays the umbrella repo**. Issues, PRs, wiki, releases, milestones and redirects are kept.
  The building blocks are extracted with `git filter-repo`, including their history.
- **All new Jouleon repositories are public** (Lukas, 2026-12-19). Their history is extracted
  with the author e-mails rewritten to the GitHub noreply address (section 6, R3).
- Each building block is a **standalone Cargo package** with its own SemVer version. First
  **via Git tags of the public repos** (no account, no token, no cost), later **on crates.io**, as
  soon as the licence tasks (#256–#261) are done. The names `jouleon`, `jouleon-core`,
  `jouleon-ai`, `jouleon-mcp`, `jouleon-fem2d` were free on crates.io on 2026-12-12.
- The **umbrella repo** holds the product version (tags `vX.Y.Z`, releases, roadmap, milestones),
  pins the building blocks to exact versions, runs the end-to-end check (reference cases, xsim,
  assistant evaluation) and builds all packages (desktop, Android, web, Python).
- A **GitHub Project** at organisation level ("Jouleon Roadmap") shows the issues of all
  repositories by milestone and repo.
- Implementation in **seven steps**, first without a move, inside the monorepo (step R0). After
  the lower building blocks (R3) there is a **go/no-go point**: if changes across several
  repos slow the waves down too much, the upper layers stay together.
- **Git support in the app** (sync of projects and library between devices, releases through
  tags, team work through branches) is part of this milestone as steps **G0–G6** with a new
  building block `jouleon-vcs`, see [git-in-the-app.md](git-in-the-app.md) (Lukas, 2026-12-14).
- Effort roughly **5–7 agent days** plus **about 1 hour for Lukas** (Claude app and project
  resources for the new repos, creating the organisation, security settings).

## 1. Starting point

One repository, one Cargo workspace with eleven crates at the same version (`2.17.1`), plus
the Flutter app in `app/`. Dependencies (state of `main` a2bf17d):

```
Layer 0  jouleon-core
Layer 1  jouleon-library   jouleon-fem2d   jouleon-surrogate      (each → core)
Layer 2  jouleon-io        (→ core, library, fem2d, surrogate optional)
Layer 3  jouleon-ai        (→ core, library, fem2d, io, surrogate)
Layer 4  jouleon-llm (→ ai)   jouleon-mcp (→ ai, library)   jouleon-py (→ ai)
         jouleon-cli (→ ai, core, library, mcp, llm)   jouleon-ffi (→ core … ai, llm)
Layer 5  app/ (Flutter, via flutter_rust_bridge → jouleon-ffi)
```

The graph has no cycles, and the layers are clean. Obstacles to a split:

- **66 path references across crate boundaries** in tests (`include_str!("../../jouleon-io/tests/data/…")`,
  `../../tests/reference`, `../../examples/…`). They break as soon as a crate stands alone.
- `jouleon-fem2d` is included as a `path` instead of a workspace dependency.
- The app finds `jouleon-ffi` through relative paths in cargokit (`app/rust_builder/*`).
- The reference cases `tests/reference` run through `jouleon-ai` tools and the CLI, so through
  almost all layers.
- Large milestones so far almost always changed several layers at once (v2.13.0: surrogate,
  io, ai, mcp, cli, ffi, app). This is the work that becomes more expensive after the split
  (section 7).

## 2. Target split

| Repository | Content (crates, folders) | depends on | Delivers | Agent role |
|---|---|---|---|---|
| `jouleon-core` | `jouleon-core` | – | crate | core-solver |
| `jouleon-fem2d` | `jouleon-fem2d` | core | crate | fem2d |
| `jouleon-library` | `jouleon-library`, part data with sources | core | crate | library-io |
| `jouleon-io` | `jouleon-io`, `jouleon-surrogate`, project format docs | core, library, fem2d | 2 crates | library-io |
| `jouleon-ai` | `jouleon-ai` (tool definitions = MCP contract), `jouleon-llm`, `tests/assistant` | core … io | 2 crates | interfaces |
| `jouleon-mcp` | `jouleon-mcp` | ai, library | crate (library + server) | interfaces |
| `jouleon-python` | `jouleon-py`, `examples/python` | ai | crate, wheels are built in the umbrella | interfaces |
| `jouleon-vcs` (new, Git support, [git-in-the-app.md](git-in-the-app.md)) | `jouleon-vcs` (Git operations through `gix`) | io, library | crate | interfaces |
| `jouleon-app` | `app/` (Flutter), `jouleon-ffi`, `docs/user`, store texts | all up to ai, llm | app sources | flutter-app |
| **`jouleon`** (umbrella) | `jouleon-cli`, `tests/reference`, `tests/oracle`, `benchmarks/xsim`, `examples/`, `docs/` (strategy, roadmap, agents, releases, wiki), release and pages workflow | all (pinned) | product releases, `cargo install jouleon-cli` | integrator, physics-verifier, task-planner, test-engineer |

In addition there are two organisation repos: **`.github`** with the shared issue and PR
templates, `CONTRIBUTING.md`, `SECURITY.md`, CLA notice and the organisation profile (GitHub applies
them to every repo of the organisation that has none of its own; possible because the organisation
holds only Jouleon), and **`jouleon-ci`** with **reusable workflows** (`workflow_call`) for
fmt/clippy/test, cargo-deny, MSRV and the Android/WASM build check plus the settings script.
`LICENSE` (AGPL-3.0-or-later) and `LICENSING.md` live in each repo itself.

Why these cuts:

- **One role, one repo** (except library-io and interfaces): the responsibilities from
  `docs/agents/` become repo boundaries, and path conflicts between parallel agents disappear.
- `jouleon-surrogate` belongs to `jouleon-io` because only sweeps and optimizers use it; this keeps
  the heavy `burn` dependency out of the core and app CI, where it is not needed.
- `jouleon-llm` belongs to `jouleon-ai` because the two are only tested together (tool set and
  model evaluation).
- `jouleon-ffi` belongs to the app: the generated Dart API depends on `api.rs`, and both always
  change together.
- The **CLI in the umbrella**, because it ties all building blocks together and checks the
  reference cases with `jouleon check`. The umbrella is therefore also a real Cargo package
  (`jouleon-cli`).

The reference cases are **not** split: they are the physical end-to-end check
and run in the umbrella against exactly the pinned versions. The verification tests of each crate
(`#[cfg(test)]`, `crates/<crate>/tests/`) move with their crate.

## 3. Cargo packages and versions

### 3.1 Versions

- The **product version** `vX.Y.Z` stays in the umbrella: tags, releases, app version (`pubspec.yaml`),
  milestones. Nothing changes for users.
- **Crates** all get the version `3.0.0` at the move and then run **independently under
  SemVer**. A break of the public API = major bump of the crate; `cargo-semver-checks` in CI
  prevents forgotten bumps. This replaces today's rule "a rename in the core needs an
  API-change task" with a machine-checked one.
- The umbrella pins every crate with `=x.y.z`. From these pins a
  **compatibility table** is created at release (`docs/releases/<tag>.md`: product version → crate versions).
- The project format version stays in `jouleon-io` (format 13 …); a new format there is a
  minor or major bump, depending on whether old files stay readable (no backward compatibility needed,
  decision by Lukas 2026-12-01).

### 3.2 How packages are obtained

| Stage | Route | When | Effort |
|---|---|---|---|
| **A (recommended to start)** | Git dependencies on tags of the public repos | from R3 | none: public repos need no token |
| **B** | crates.io (public) | after the licence tasks #256–#261 and the decision to publish the sources | Trusted Publishing from GitHub Actions, no permanent token |
| (not recommended) | own registry (self-hosted Kellnr, Cloudsmith) | – | operation or cost with no benefit over A |

Cargo allows Git **and** a version in one line; locally and in CI the Git tag applies, and after
publishing on crates.io later, the version applies. The switch from A to B is therefore a
one-line change per dependency:

```toml
[workspace.dependencies]
jouleon-core = { git = "https://github.com/jouleon/jouleon-core", tag = "v3.0.0", version = "3.0.0" }
```

Stage A needs no secret: all Jouleon repos are public (Lukas, 2026-12-19), so Cargo fetches the
Git tags anonymously, locally, in CI and in cloud sessions. The earlier plan of an organisation
secret `JOULEON_DEPS_TOKEN` with `insteadOf` rewriting (needed only for private repos) is dropped.

Note on stage B: a package on crates.io is public and permanent (only "yank", no
deletion). So publish only after the licence decision and with a CLA in every repo.

### 3.3 Publishing and bumping

- Each building block repo uses **release-plz** (MIT/Apache-2.0): it maintains `CHANGELOG.md`, proposes
  the version bump through a release PR and sets the tag after the merge (stage A) or
  publishes (stage B).
- After a tag, the repo notifies the dependent repos and the umbrella through `repository_dispatch`.
  There a small workflow opens a **bump PR** (enter the new version, `cargo update -p`),
  and its CI checks compatibility. For crates.io (stage B) Dependabot can do this.
- The order of a bump follows the layers from section 1: core → library/fem2d → io → ai →
  mcp/python/app → umbrella.

## 4. The umbrella repo `jouleon`

Tasks:

1. **Product:** tags, releases, release notes, roadmap, `milestones.json`, wiki source
   `docs/wiki/`, web demo on GitHub Pages.
2. **Integration:** one Cargo workspace with `jouleon-cli` and the pins of all building blocks;
   the release pipeline fetches `jouleon-app` at the pinned tag and builds Windows, Linux, Android
   and web from it, plus the wheels from `jouleon-python`. `release.yml` moves here almost unchanged.
3. **Check:** `jouleon check tests/reference`, Python oracle, xsim benchmark and
   assistant evaluation run on every bump PR and on `main`. A release is only possible
   if this check was green on exactly the pinned versions.
4. **Governance:** `AGENTS.md`, `docs/agents/` (roles, backlog rules, physics review) and
   `docs/strategy.md` apply to all repos; each building block repo has a short `AGENTS.md` of its own
   that points to them and holds the rules of its area.
5. **Local work across several repos:** `scripts/workspace.sh` clones all repos side by side
   and writes a `.cargo/config.toml` with `[patch."https://github.com/jouleon/jouleon-core"]
   jouleon-core = { path = "../jouleon-core" }` and so on. With this, a change across repos is built and tested locally as it is
   today in the monorepo; `scripts/check-all.sh` calls `check.sh` in all
   repos. Git submodules are deliberately **not** used (detached HEADs, double
   upkeep of the pins).

## 5. Organisation `jouleon` and Project

- **Organisation (Lukas, 2026-12-19):** a new organisation `jouleon` on the free plan, created by
  Lukas in the browser (github.com/account/organizations/new); Lukas is owner. If the name is
  taken: `jouleon-dev`, then `jouleon-sim`. Rievadt stays the organisation of the app family and
  gets no Jouleon repos. Later, teams per role if other people join.
- **Public repos (Lukas, 2026-12-19):** every new repo is created public. Standard
  GitHub-hosted runners are free for public repos, so the CI budget limit largely falls away; the
  free organisation has its own quota and shares nothing with Rievadt or the personal account.
  Private repos of the organisation (the umbrella, if it is still private at the transfer) use the
  2000 free minutes of the free plan; no payment method, so no surprise costs.
- **Settings of every public repo** (organisation defaults where GitHub has them, the rest by the `jouleon-ci` script, see
  `todo-vor-veroeffentlichung` of 2026-12-12): secret scanning with push protection, Dependabot
  alerts and updates, private vulnerability reporting with a `SECURITY.md`; Actions approval for
  fork PRs of external contributors and read-only default workflow permissions; wiki off (only
  the umbrella has a wiki, editing restricted to collaborators); CLA notice and CLA Assistant
  before the first external PR (#256); branch ruleset with required checks.
- **Claude:** install the Claude GitHub app on the organisation `jouleon` with "All repositories";
  enter the new repos as resources in the Claude project, otherwise cloud sessions cannot reach
  them.
- **GitHub Project "Jouleon Roadmap"** (Projects v2, in the organisation): all issues of the
  organisation's repos (added automatically with the filter `org:jouleon`),
  views *Roadmap* (timeline from the milestone dates), *Board by status* and *Table
  by repo*. Milestones stay in the umbrella; issues in building block repos get a field
  "Milestone" in the Project, because GitHub milestones do not span repos.
- **Labels** (`agent-task`, `role:*`, `status:*`, `phase:*`, `ci:full`, `cross-repo`) are organisation defaults
  (repository labels of the organisation) and are added to the transferred umbrella by script.

## 6. Implementation in steps

Each step is an issue in the milestone v3.0.0. Up to and including R2 everything stays in one
repo and can be rolled back at no cost.

| Step | Content | Done when | Who |
|---|---|---|---|
| **R0 – Preparation in the monorepo** | Resolve all 66 path references across crate boundaries (copy test data into the crate or move tests to the umbrella); `jouleon-fem2d` as a workspace dependency; package metadata (`description`, `readme`, `keywords`, `categories`) and a README per crate; workspace dependencies with `version`; `cargo-semver-checks` baseline; cargokit path of the app as one variable | `cargo package --workspace` and `cargo publish --dry-run --workspace` green; `check.sh` green; no crate reads files outside its folder | Agent (integrator) |
| **R1 – Organisation `jouleon` and decisions** | Create the organisation `jouleon` (free plan), Claude app with all repositories, project resources, e-mail privacy settings of the GitHub account; decision on stage A/B | Cloud session can read a test repo `jouleon/jouleon-…` | **Lukas** (~1 h), instructions in the issue |
| **R2 – Transfer the umbrella, `jouleon-ci`** | Transfer `lki1354/Jouleon` → `jouleon/jouleon`; repos `.github` (templates) and `jouleon-ci` (reusable workflows, settings script); labels; create the org Project | Redirects work, CI runs green in the new place, wiki sync and milestone sync run | Lukas (transfer, 1 click) + agent |
| **R3 – Lower layers** | Extract `jouleon-core`, `jouleon-fem2d`, `jouleon-library` with history, CI through shared workflows, release-plz, tag `v3.0.0`; switch the umbrella to Git tags, delete the folders in the umbrella; `scripts/workspace.sh` | Umbrella builds only from the new repos, all reference cases green, Android/WASM check of the core green in the core repo | Agent |
| **Go/no-go** | Measure over one wave: number of cross-repo PRs, lead time, Actions minutes compared with before | Lukas decides: continue with R4 or keep the upper layers in the umbrella | Lukas |
| **R4 – Middle and upper layers** | `jouleon-io` (+ surrogate), `jouleon-ai` (+ llm, `tests/assistant`), `jouleon-mcp`, `jouleon-python` | as R3; MCP server and wheels from the umbrella release work | Agent |
| **R5 – App** | `jouleon-app` with `app/` and `jouleon-ffi`; cargokit and frb codegen moved to the own repo; release workflow in the umbrella builds the app at the pinned tag | Release trial run (`workflow_dispatch`) produces the same packages as v2.14.x; web demo runs | Agent |
| **R6 – Completion** | Move open issues into the building block repos by transfer; adapt `AGENTS.md`, `docs/agents/`, `docs/strategy.md` §4.1, `docs/development.md`, wiki and project memory; compatibility table in the release; first release v3.0.0 from the combined set | Release v3.0.0 with pins published; a sample agent completes a single-repo task and a cross-repo task following the new instructions | Agent, tag by Lukas |

**R0 result (2026-12-19, #319):** every crate reads only files in its own folder; shared test
data is copied below `crates/<crate>/tests/shared/` and checked by `scripts/test-data.sh`
(`docs/development.md`, "Each crate on its own"). Tests that need the whole repository moved to
the umbrella crate `jouleon-cli` (reference case runner, example-project check). The dev-dependency
cycle `jouleon-io` → `jouleon-ai` is gone (the cross-check of `evaluate` against the tools now
lives in `jouleon-ai`). The example prompts moved to `crates/jouleon-ai/tests/assistant/`.
`cargo publish --dry-run --workspace` builds all 11 packages; `scripts/semver-check.sh` compares
the APIs with the last release tag. Cargokit reads the path of `jouleon-ffi` from
`app/rust_builder/ffi_crate_path`.

**R3 result (2026-12-19, #322):** `jouleon-core`, `jouleon-fem2d` and `jouleon-library` are
public repos of the organisation with their history (`git filter-repo` with the noreply
mailmap), version 3.0.0, CI through `jouleon-ci@v1`, release-plz in git-only mode (tags
`vX.Y.Z`, the first one `v3.0.0` at the merge of the setup PR), Dependabot and
`scripts/check.sh`. The umbrella pins them as `git` + `tag = "v3.0.0"` + `version`; the folders
are gone here. `scripts/workspace.sh` (clones + `[patch]`), `scripts/check-all.sh` and the
workflow `bump.yml` (bump PR after a `crate-released` dispatch, weekly fallback) are in place.
The other crates keep the workspace version 2.17.1 until they move (R4, R5).

**R4 result (2026-12-20, #323):** `jouleon-io` (with `jouleon-surrogate` in a subfolder),
`jouleon-ai` (with `jouleon-llm` in a subfolder), `jouleon-mcp` and `jouleon-python` (`jouleon-py`
plus the Python examples) are public repos of the organisation with their history (same
filter-repo and mailmap as R3), version 3.0.0 and the R3 setup. A repo with two crates is one
Cargo workspace with one shared version and one tag `vX.Y.Z` (release-plz version group).
`jouleon-python` runs maturin and pytest in its own CI; its tests read copies of the reference
cases and example projects in `tests/shared/`. The umbrella pins all of them as `git` + `tag` +
`version` (jouleon-python under `[workspace.metadata.pins]`, from which the release workflow
builds the wheels with the product version); the folders and `scripts/semver-check.sh` are gone
here. The project format docs stay in the umbrella's `docs/` for now. Left in this workspace:
`jouleon-cli` and `jouleon-ffi` (moves with the app in R5).

**R5 result (2026-12-20, #324):** `jouleon-app` is a public repo of the organisation with the
history of `app/`, `crates/jouleon-ffi` (now `jouleon-ffi/` at the repo root), `docs/user`,
`docs/store`, `docs/privacy.md`, `docs/web-demo.md`, `scripts/package`, `scripts/web`, the German
text check and `assets/` (same filter-repo and mailmap as R3). Cargokit (`ffi_crate_path`) and
the frb codegen point to `jouleon-ffi/`. Unlike the building blocks, its version is the **product
version** (`app/pubspec.yaml` = its `Cargo.toml`), and its workflow `tag.yml` tags a new version
`vX.Y.Z` on `main` (no release-plz; `jouleon-ffi` is `publish = false`). Its CI runs the Rust
gates through `jouleon-ci@v1` plus the Flutter, Android and web demo jobs that left the umbrella's
`ci.yml`. The umbrella pins it under `[workspace.metadata.pins]` (first pin `v2.17.1`);
`release.yml` resolves the pin in a job `app` (a manual run may name another ref in `app_ref`)
and checks jouleon-app out at the root of every app job, so the packaging steps run unchanged.
The app's copies of the example projects and of the issue form are checked by
`scripts/test-data.sh --repo` in the umbrella's CI. Left in this workspace: `jouleon-cli`, the
reference cases, examples, benchmarks, docs and the release pipeline.

**R6 result (2026-12-20, #325):** `docs/agents/` (repositories, where issues live, single-repo and
cross-repo tasks), the subagent definitions in `.claude/agents/`, `AGENTS.md`,
`docs/strategy.md` §4.1, `docs/development.md` and the wiki describe the split layout; each
building block repository has had its own `AGENTS.md` since its move. `scripts/pins.sh` prints the
compatibility table (`table`), and `release.yml` stops a release from v3.0.0 on whose notes lack
it (`check-notes`). Found while writing the cross-repo rules: Cargo treats every Git tag as a
source of its own, and a `[patch]` cannot merge two tags of one repository ("patches must point
to different sources"). So a new tag of a lower building block has to be pinned (and released)
by every repository above it before the umbrella bumps it; `scripts/pins.sh check-lock` (in
`scripts/check.sh` and CI) stops a bump that would link a building block twice. Bump PRs exist only
in the umbrella (`bump.yml`); in the building blocks the pin bump is a manual step of the
cross-repo task until it is automated or stage B (crates.io, SemVer ranges) makes it
unnecessary. Open issues whose work lies in one building block are transferred to its repository; tasks of
the milestone and cross-repo follow-ups stay here. Still open in R6: the release v3.0.0 itself,
after the Git support (G0–G6) and with Lukas' tag.

**Git support in the app (G0–G6, Lukas 2026-12-14):** the steps of
[git-in-the-app.md §7](git-in-the-app.md#7-implementation-steps-milestone-v300) run inside this
milestone: G0–G2 (spike, canonical files, semantic merge) in parallel with R4–R5, G3–G6
(`jouleon-vcs`, sync, tags and branches in the app, completion) after R5 and before R6.
Issues #351–#357.

History: `git filter-repo --path crates/jouleon-core/ --path-rename crates/jouleon-core/:
--mailmap mailmap.txt` (and accordingly for each building block) keeps commits and authors. The
`Implemented-by` trailers are kept as a result. Because the repos are public, the same pass maps
the private author and committer e-mail of older commits to the GitHub noreply address
(`mailmap.txt` lives only on the machine that runs the extraction, it is not committed); the
new repo is pushed only after `git log --format='%ae %ce' | sort -u` shows no private address.
Creating a repo public is a step for Lukas or needs his go per repo, because it cannot be undone
once the history is out.

## 7. Way of working after the split

- **Single-repo task** (the normal case for physics in core/fem2d, library, UI): as today,
  one branch, one PR, in the respective repo.
- **Cross-repo task** (new feature across the layers): same branch name in all
  repos involved, label `cross-repo`, the PR description links the other PRs. In the meantime, lower PRs
  point to the branch above with `rev = "<sha>"`; the integrator merges
  from the bottom up, tags, and switches the upper PRs to tags before they are merged.
- **Contracts** become versions: public core API (SemVer + `cargo-semver-checks`),
  `jouleon-ai::tools` (tool names and schemas: major bump on change), `jouleon-ffi`
  `api.rs` (only in the app repo), project format (in `jouleon-io`).
- **Physics review** stays mandatory for PRs in core, fem2d, library and io; the end-to-end
  reference cases in the umbrella are the last gate before a release.
- **CI:** each building block repo checks only itself (Linux), Windows only in the app repo on `main`
  and in the umbrella release. A change in the core only therefore costs fewer minutes than the
  whole workspace does today. A change across repos costs more (CI in every repo involved plus bump PRs).

## 8. Trade-offs

| Gains | Loses |
|---|---|
| Core, FEM and MCP usable as standalone packages (also for the NILM field lab, Python users, third-party tools) | Cross-cutting features need several PRs in a fixed order |
| Clear boundaries per agent role, fewer conflicts in parallel waves | Version upkeep and bump PRs (partly automated) |
| Smaller, faster CI for single-repo changes | More setup: 10 repos, secrets, shared workflows |
| Machine-checked API contracts (SemVer) instead of convention | Cloud sessions need all repos as resources; locally a script for the combined set |
| Later publication of single parts (e.g. only the core) possible | Issues and milestones are spread out (the Project evens this out) |

The alternative "keep the monorepo, still publish the crates" already reaches the package part
with R0 alone. So R0 is useful in any case, and the go/no-go point after R3 keeps
the rollback cheap.

## 9. Risks

| Risk | Countermeasure |
|---|---|
| Waves get slower because almost every feature touches several layers | Go/no-go after R3; if needed, keep the upper layers (ai, mcp, python, cli) together in the umbrella |
| The extracted history publishes the private author e-mail of old commits | `git filter-repo` runs with `--mailmap` to the GitHub noreply address in the same pass (R3–R5); check with `git log --format='%ae %ce' \| sort -u` before the first push |
| Public repos receive external PRs before the CLA is in place | CLA notice and CLA Assistant from `jouleon-ci` in every repo before it is created public (#256); Actions approval for fork PRs |
| Cloud sessions cannot reach the new repos (proxy bound to configured repos) | R1: enter repos in the Claude project, test read access as acceptance criterion |
| flutter_rust_bridge codegen and cargokit expect the monorepo layout | `jouleon-ffi` moves with the app; paths reduced to one variable in R0 |
| Release pipeline breaks at the move | Trial run through `workflow_dispatch` in R5 before the first tag; old workflow stays until then |
| Jouleon CI runs out of Actions minutes | Public repos run on free standard runners; the organisation's own quota is separate from Rievadt and the personal account; Jouleon CI stays Linux-only on PRs (as today) |
| Organisation name `jouleon` is taken | Fallback `jouleon-dev`, then `jouleon-sim`; repo and crate names stay the same, only URLs change |

## 10. Open decisions for Lukas

1. ✅ Organisation: new organisation `jouleon` (Lukas, 2026-12-19; replaces Rievadt of 2026-12-12).
2. ✅ All new Jouleon repos are public (Lukas, 2026-12-19). Stage A (Git tags of the public
   repos) to start, stage B (crates.io) only after the licence tasks – recommendation: do so.
3. Start of the milestone and go/no-go after R3.
