# Plan: Git support in the app (part of v3.0.0)

As of 2026-12-14. Request from Lukas (2026-12-14): add Git support to the app, with sync of
the library and projects between devices, releases through tags and team work through
branches, as part of the milestone in which Jouleon is split into several repositories
(**v3.0.0**, plan [multi-repo-strategy.md](multi-repo-strategy.md)). Like the rest of v3.0.0
it starts only when Lukas triggers it.

This document is the plan; the section "Status" says what has been built.

## Status (2026-12-22)

- **G0 decided:** `gix` 0.91 cannot push, and its HTTP transport needs reqwest 0.13 with
  aws-lc and the platform verifier (C and Java glue that is a poor fit for Android). So `gix` is
  used **only for local work** (objects, refs, history, pack indexing), and `jouleon-vcs` has
  its **own smart-HTTP client** (protocol v0/v1, fetch and push) on ureq + rustls (ring
  provider) with the operating system's root certificates; remotes in a local folder (network
  drive) work by copying objects. No libgit2 and no `git` program at run time, on any target
  (report in #351).
- **Formats:** project format stays **13** (project files already hold inputs only, and
  `ProjectDocument::to_json` is canonical); the library goes from format 3 to **4**, which adds
  the record file (one part per file). The plan below originally said "project format 14,
  library format 3"; that is corrected.
- **G1–G6 implemented:**
  - G1/G2: canonical files, record files and merge by meaning in
    [jouleon-library](https://github.com/jouleon/jouleon-library) (`src/file.rs`,
    `src/merge.rs`) and [jouleon-io](https://github.com/jouleon/jouleon-io)
    (`src/workspace.rs`: layout, manifest, readable diff, `merge_file`); `jouleon diff` and
    `jouleon merge` (Git merge driver) in `crates/jouleon-cli/src/vcs.rs` here.
  - G3: new repo and crate [jouleon-vcs](https://github.com/jouleon/jouleon-vcs) (workspace,
    sync, branches, tags, history, restore, pull request links, GitHub device flow).
  - G4/G5: [jouleon-app](https://github.com/jouleon/jouleon-app)
    (`app/lib/src/features/workspace/`: Settings → Workspace card, sync status chip, conflict
    dialog, workspace screen with changes, branches, history, versions and team library; bridge
    in `jouleon-ffi`). GitHub sign-in uses the device flow with the OAuth app "Jouleon" of the
    organisation (public client id in the app, no secret); tokens only in the OS key store.
  - G6: read-only assistant/MCP tool `workspace_changes_since_tag` in
    [jouleon-ai](https://github.com/jouleon/jouleon-ai) (`src/tools/workspace.rs`), user guide
    chapter "Sync and versions with Git" in jouleon-app, wiki page Git-Support, file layout in
    [project-format.md](../project-format.md#git-workspaces).
- **Follow-up in v3.2.0** ([release notes](../releases/v3.2.0.md)): released versions open
  read-only in the project editor, "Compare" calculates two versions and shows their results side
  by side, the app creates pull requests and releases (project file, PDF report) on GitHub, and
  Android can sync in the background about every hour (off by default). jouleon-vcs 3.0.2 closes
  two ways to lose data during a pull.
- **Open:** the field test by Lukas on two devices with a private GitHub repository (G6 "done
  when", #357), now including the background sync on a real device and the GitHub calls of the
  app. Not built (yet): material files under `library/materials/` (no real data exists yet),
  results comparison of own circuits, pull requests and releases through the API of hosts other
  than GitHub (the app opens the compare page there).

## Summary

- The user's projects and their own part library live in a **Jouleon workspace**: an ordinary
  Git repository on the device. The app commits on save, pulls when it opens and pushes in the
  background. Any Git host works (GitHub, GitLab, Gitea, a self-hosted server, or a plain
  folder on a network drive); there is **no Jouleon server**, and the app stays fully usable
  offline (local first).
- **Sync between devices** (desktop and Android) is "the same workspace cloned on each
  device". Conflicts are merged **by meaning** (parts and study parameters by id), not line
  by line; only a true conflict (same value changed on both devices) asks the user.
- **Releases through tags:** a project or the library gets a released version
  (`project/<slug>/v1.2.0`, `library/v1.3.0`) with notes; old versions open read-only and can
  be compared with the current one (parameters and results side by side).
- **Team work through branches:** branch, switch, history with readable changes
  ("f_sw 200 kHz → 250 kHz"), merge with the same semantic merge, and on GitHub/GitLab a link
  or button to open a pull/merge request. A team library is a workspace of its own that
  projects pin at a tag, like the building blocks of Jouleon itself pin each other after
  the split.
- New building block **`jouleon-vcs`** (Rust, Git through the pure-Rust `gix`), so the
  same code runs on Windows, Linux and Android; the merge logic sits in `jouleon-io` and
  `jouleon-library`, the screens in `jouleon-app`.
- Implementation in **seven steps G0–G6** inside v3.0.0, after the app has its own repo (R5).
  Effort roughly **7–9 agent days**; the v3.0.0 date moves from 2027-01-29 to **2027-02-12**.

## 1. Why it belongs to the split

- After the split, Jouleon itself is built from repos that pin each other at tags (stage A in
  [multi-repo-strategy.md §3](multi-repo-strategy.md#3-cargo-packages-and-versions)). The same
  model fits the user's data: a project pins the team library at a tag, a released project is
  a tag, team work is branches. One way of thinking for developers and users.
- The new code is a building block with clear boundaries (`jouleon-vcs`), so it is planned as
  its own repo from the start instead of being cut out of the monorepo later.
- The app moves into `jouleon-app` in R5; the Git screens are its first larger feature there
  and test the cross-repo workflow (§7 of the split plan) in practice: `jouleon-vcs` →
  `jouleon-io`/`jouleon-library` → `jouleon-ffi` → app.

## 2. Workspace layout

A workspace is a Git repository with a fixed layout, so that diffs and merges stay small:

```
jouleon-workspace.json        # manifest: format version, name, pinned library workspaces
projects/<slug>.jouleon       # one project per file, canonical JSON (see below)
library/parts/<id>.json       # one part per file (instead of one user_library.json)
library/materials/<id>.json   # core materials, thermal materials (not built yet, see Status)
.gitignore                    # results cache, models, local settings
.gitattributes                # merge driver "jouleon" for *.jouleon and library/**/*.json
```

Rules:

- **Canonical JSON:** `jouleon-io` and `jouleon-library` write keys in a fixed order, fixed number
  format and one value per line, so the same content always gives the same bytes and a change
  of one parameter is a one-line diff. The planned ZIP container for `.jouleon` (binary
  results) is **not** used inside a workspace: results go to an ignored cache
  (`.jouleon-cache/`) and are recalculated after a pull. A released tag can carry the results
  as a release asset instead.
- **No binary files** in the workspace (no AI models, no plots). Datasheet PDFs stay outside or
  are linked by URL; Git LFS is out of scope.
- The current `user_library.json` is converted once into `library/parts/` when a workspace is
  created; the app keeps working without a workspace (as today) for users who do not want Git.

## 3. Sync between devices

- **Settings → Workspace:** create a new workspace, clone one (URL), or connect the existing
  folder to a remote. Sign-in by personal access token for any host; for GitHub additionally
  the **OAuth device flow** (code shown in the app, no password typed). Tokens are stored in
  the OS key store (Windows Credential Manager, Secret Service on Linux, Android Keystore),
  never in the workspace.
- **Automatic mode (default):** every save is a commit with a generated message
  ("Buck 48→12 V: f_sw 200 kHz → 250 kHz"); pull on app start and when a project opens; push
  a few seconds after the last save. Offline, commits pile up locally and go out later.
- **Manual mode:** a sync button with a list of local changes and a commit message field, for
  users who want clean history.
- **Conflicts:** a custom merge in `jouleon-io` and `jouleon-library` merges three versions
  (base, mine, theirs) by id: different parts, different studies or different parameters
  merge silently; only the same value changed on both sides opens a dialog "mine / theirs /
  both as copies". The same merge is registered as a Git merge driver for users who also use
  the Git command line.
- Status in the app bar: synced, changes pending, offline, conflict.

## 4. Releases through tags

- **"Release version"** on a project or the library: version number (SemVer suggested from the
  last tag), notes; creates an annotated tag `project/<slug>/vX.Y.Z` or `library/vX.Y.Z` and
  pushes it. Optionally, on GitHub/GitLab, a release with the PDF report and the results as
  assets (through the host API, only when signed in with that host).
- **Versions list** per project: open a tagged version read-only, **compare** two versions
  (parameter table with changes highlighted, losses and temperatures side by side, plots
  overlaid in the plot tab).
- **Pinned team library:** the manifest names library workspaces with a tag
  (`{ "url": "…/team-parts", "tag": "library/v1.3.0" }`); parts resolve from the pinned
  version, read-only. The app shows when a newer tag exists and offers an update, like a bump
  PR.

## 5. Team work through branches

- **Branches:** create, switch, delete; the current branch is shown in the app bar. A branch
  switch with unsaved changes asks to commit or discard.
- **History** per project and per part: list of commits with author, time and the readable
  change list from the semantic diff; restore an older state as a new commit (no history
  rewrite in the app).
- **Merge** a branch into the current one with the semantic merge of §3.
- **Review on the host:** "Open pull request" opens the compare page of GitHub/GitLab/Gitea in
  the browser (no API needed); with a signed-in GitHub/GitLab account the app can also create
  the pull/merge request and show its state. Reviews themselves happen on the host.
- Rebase, cherry-pick, submodules and force-push stay out of the app on purpose; the
  workspace is a normal repo, so power users can use any Git tool.

## 6. Architecture

| Part | Where | Content |
|---|---|---|
| `jouleon-vcs` (new crate and repo `jouleon/jouleon-vcs`) | layer 2, depends on `jouleon-io`, `jouleon-library` | open/init/clone, status, commit, fetch, pull, push, branches, tags, log; credentials callback; no UI, no physics |
| Semantic diff and three-way merge | `jouleon-io` (projects), `jouleon-library` (parts, materials) | pure functions on documents, no Git; also used by "compare versions" |
| Canonical JSON writer, workspace manifest, library split | `jouleon-io`, `jouleon-library` | library format 4 (record files); project format stays 13 (corrected from "project format 14, library format 3", see Status) |
| Bridge | `jouleon-ffi` in `jouleon-app` | DTOs for status, log, diff, conflicts; background sync as a stream |
| Screens | `jouleon-app` | settings page, sync status, history, versions, compare, branches, conflict dialog; desktop and phone layout |
| CLI and MCP (read-only first) | umbrella `jouleon-cli`, `jouleon-ai` | `jouleon diff a.jouleon b.jouleon`, `jouleon merge` (Git merge driver); assistant tool "what changed since tag X" only through `jouleon-ai::tools` |

- **Git library:** `gix` (gitoxide, MIT/Apache-2.0, pure Rust) is preferred: it builds for
  Android and keeps the licence rule (no GPL linked). G0 checks that `gix` covers clone,
  fetch, commit, merge-base, tag and **push** over HTTPS on all targets. If push or another
  operation is still missing, the fallback is: `gix` for local work plus the system `git`
  program as an external process on desktop (like Gmsh), and on Android the missing part
  through the host's HTTP API. `git2`/libgit2 (GPL-2.0 with linking exception) is only taken
  after an explicit decision by Lukas.
- **Web demo:** no Git (the browser has no file system); upload/download stays.
- **Physics:** none. The merge never changes values, it only chooses between them; recalculation
  after a merge runs the normal core.

## 7. Implementation steps (milestone v3.0.0)

| Step | Content | Done when | Depends on |
|---|---|---|---|
| **G0 – Spike and decisions** | `gix` feature check on Linux, Windows, Android (clone, commit, fetch, merge-base, tag, push with token); workspace layout and canonical JSON fixed in `docs/project-format.md`; decision on the fallback | Short report in the issue; a test pushes to a local bare repo and to a GitHub test repo from Linux and from the Android emulator | R0 |
| **G1 – Canonical files and library split** | Canonical JSON writer (project format stays 13), library format 4 (`library/parts/<id>.json`), migration of `user_library.json`, results cache outside the file | Save → load → save gives identical bytes for all examples; changing one parameter gives a one-line diff | R4 (`jouleon-io`, `jouleon-library` repos) |
| **G2 – Semantic diff and merge** | Three-way merge and readable change list for projects and library; `jouleon diff` / `jouleon merge` in the CLI; Git merge driver | Property tests: merge of independent changes = both applied, merge is symmetric, true conflicts reported exactly once; a table of 20 hand-written merge cases green | G1 |
| **G3 – `jouleon-vcs`** | New repo and crate; clone/init, status, commit, pull (fetch + semantic merge), push, branches, tags, log; token and device-flow credentials via callback | Integration tests against a local bare repo (`file://`) and a `git http-backend` in CI; builds for `aarch64-linux-android` | G0, G2 |
| **G4 – Sync in the app** | Settings → Workspace, key store, automatic and manual mode, status in the app bar, conflict dialog, background sync on Android | Two app instances (desktop + emulator) edit different parameters of one project offline, sync, and both end with the same file; same parameter → dialog | G3, R5 (`jouleon-app` repo) |
| **G5 – Tags and branches in the app** | Release version, versions list, read-only open, compare view, pinned team library with update hint; branches, history, merge, "Open pull request" | Test script on a sample workspace: release v1.0.0, change, release v1.1.0, compare shows exactly the changed parameters; branch → change → merge → history shows both commits | G4 |
| **G6 – Completion** | User guide chapter, wiki page, assistant tool "changes since tag", phone layout check, release notes | Field test by Lukas on two devices with a private GitHub repo; all reference cases green | G5 |

G0–G2 can run while R4–R5 are in progress (they touch only `jouleon-io`/`jouleon-library`);
G3–G6 run after R5. If Lukas decides at the go/no-go point after R3 to keep the upper layers
together, `jouleon-vcs` lives in the umbrella instead and the steps stay the same.

## 8. Risks

| Risk | Countermeasure |
|---|---|
| `gix` lacks push or a transport on some target | G0 checks first; fallback in §6; the plan does not depend on libgit2 |
| Merge conflicts in JSON frustrate users | Canonical one-value-per-line files plus semantic merge by id; conflicts only for the same value |
| Tokens leak through the workspace or logs | Tokens only in the OS key store; workspace `.gitignore` written by the app; log output masks URLs with credentials |
| Large results or models bloat the repo | Results in an ignored cache, models never in the workspace, size warning before commit (reuse the file size limit of #222) |
| Android kills background sync | Sync on app start and on save in the foreground; background only as best effort with WorkManager |
| Users who do not want Git | Workspace is optional; without one the app works exactly as today |

## 9. Open decisions for Lukas

1. Recommended: Git support as part of v3.0.0 (steps G0–G6), date moved to 2027-02-12 – taken
   as recommended (Lukas, 2026-11-30: always take the recommendation).
2. `gix` as the Git library; libgit2 only with an explicit decision. – Decided in G0: `gix` for
   local work plus an own smart-HTTP client (see Status); no libgit2.
3. Whether GitHub OAuth device flow needs a registered OAuth app under the organisation `jouleon` (client id only,
   no secret) – needed for G4, about 10 minutes for Lukas. – Done: OAuth app "Jouleon"
   registered by Lukas, client id in the app.
