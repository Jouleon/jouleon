# Releasing Jouleon

Step-by-step checklist for a release, the one-time setup of Windows code signing and of the
Android upload key and Google Play entry. The release
workflow is `.github/workflows/release.yml`; what it checks is listed in
[docs/agents/verification/ci-gates.md](agents/verification/ci-gates.md#release-workflow-githubworkflowsreleaseyml).

Roles: agents prepare the release PR (version, notes, docs). **Lukas** merges it, creates the
tag, runs the manual smoke test and publishes the release. Agents never create tags or releases.

## 1. Before the release

- [ ] All issues of the milestone are closed or moved; no open `bug` issue with high priority.
- [ ] The last CI run on `main` is green, including the Windows jobs (full CI runs on every push
      to `main`).
- [ ] Windows signing: **v1.0.0 ships unsigned** (Lukas, 30.11.2026); nothing to set up. Only
      if signing has been set up later (section 5, optional), check under *Settings → Secrets
      and variables → Actions* that all its secrets and variables exist.

## 2. Release PR

Since the multi-repo split R5 (#324) the app lives in
[jouleon-app](https://github.com/jouleon/jouleon-app), and a release takes two PRs, merged in this
order:

1. **App PR in jouleon-app:** the version `X.Y.Z` (no pre-release suffix) in `app/pubspec.yaml`
   (`version: X.Y.Z`; the Windows/Linux builds and the package file names use it) and in its
   `Cargo.toml` (`[workspace.package] version`), `cargo update -w`, and `docs/user/README.md` of jouleon-app
   updated for new or changed features. `scripts/package/version.sh` there checks that both
   versions agree. After the merge its workflow `tag.yml` tags `vX.Y.Z` itself.
2. **Release PR here**, on a branch `agent/<task-id>-release-vX.Y.Z` (or as part of the release
   task), with the checklist below.

- [ ] **Version** here: `Cargo.toml`, `[workspace.package] version = "X.Y.Z"` (jouleon-cli
      inherits it; the Python wheel gets it from the release workflow), and the pin
      `jouleon-app = { …, tag = "vX.Y.Z", version = "X.Y.Z" }` under
      `[workspace.metadata.pins]` (the bump PR of `bump.yml` may already carry it).
- [ ] **Regenerate `Cargo.lock`:** `cargo update -w` (updates only the workspace crates; never
      edit the lock file by hand).
- [ ] **Release notes** `docs/releases/<tag>.md`, English, named exactly like the tag
      (`v1.0.0.md` for `v1.0.0`, `v1.1.0-beta.md` for `v1.1.0-beta`). Structure as in the
      previous notes: summary, what is new, downloads table with the file names of this
      version, known limitations, what comes next.
- [ ] **Compatibility table** (from v3.0.0 on, multi-repo split R6 #325): a section
      `## Compatibility` in the release notes with the output of `scripts/pins.sh table`
      pasted unchanged (product version → tag of every repository). Run it after the version
      and the pins are final. `release.yml` stops the release if the table is missing or does
      not match `Cargo.toml` (`scripts/pins.sh check-notes docs/releases/<tag>.md`).
- [ ] **Pins consistent:** every building block pinned here is the newest tag that all repos
      above it pin as well (`scripts/pins.sh check-lock`, part of `scripts/check.sh`; see
      [docs/agents/README.md](agents/README.md#cross-repo-tasks)).
- [ ] `docs/roadmap.md`: status of the milestone (German).
- [ ] `scripts/check.sh` passes; the PR template is filled in.
- [ ] Optional dry run before merging: *Actions → Release → Run workflow* on the release branch
      (input `app_ref` empty = the pinned app tag, or a branch of jouleon-app before it is tagged).
      It builds, signs (only if set up), smoke-tests and uploads the packages as workflow artifacts,
      but creates no release. The tag check is skipped; the packages carry the pubspec version.

Lukas merges the PR. The release notes must be on `main` **before** the tag is created; the
workflow reads them from the tagged commit.

Before creating the tag, start the workflow **Cross-simulator benchmark** (`xsim.yml`) by hand on `main`
(Actions → Run workflow, about 35 min). It fails if the kernel is more than 1.5x slower than
`benchmarks/xsim/baselines/ubuntu-latest.json` or misses an accuracy tolerance; see
[benchmarks/xsim/README.md](../benchmarks/xsim/README.md) for refreshing the baseline.
The release run itself runs the benchmark again (job *Cross-simulator benchmark*) and publishes
its report with the web demo as `https://jouleon.github.io/jouleon/benchmark/`; there a failed
gate is only a warning, so this manual run before the tag is the gate.

## 3. Tag and release run (Lukas, GitHub web UI)

1. *Releases → Draft a new release*.
2. *Choose a tag* → type `vX.Y.Z` → *Create new tag: vX.Y.Z on publish*. Target: `main`.
   The tag ruleset of this repository restricts tag creation; only repository admins bypass it
   (bypass list, added for v3.0.0). Without that entry GitHub refuses the tag with "Cannot create
   ref due to creations being restricted".
3. Title `Jouleon vX.Y.Z`. Paste the content of `docs/releases/vX.Y.Z.md` as the description.
4. Tick **Set as a pre-release** (for every release, also a plain version), so the release is not
   shown as *Latest* while the packages are still being built. Press *Publish release*. This
   creates the tag and starts the release workflow.
5. *Actions → Release*: wait for the run (an hour or more; Linux, Windows and the two Python
   wheels).
   The workflow attaches all packages to the existing release (it only creates a release itself
   when none exists for the tag). Check in the run:
   - [ ] all jobs green;
   - [ ] the step *Signing mode* of the Windows job prints the expected mode: `none` with the
     notice "NOT signed" for an unsigned release (v1.0.0), `azure` or `pfx` once signing is set
     up; when signed, *Verify signatures* lists every `.exe`/`.dll` and the MSI with "OK";
   - [ ] the release has 13 files: `.msi`, `-windows-x64.zip`, `.AppImage`, `.tar.gz`, two
     `.whl`, `.apk`, `.aab`, `-web.zip`, from v3.12.0 on `jouleon-cli-…-windows-x64.zip`,
     `jouleon-cli-…-linux-x64.tar.gz` and `jouleon-mcp-….mcpb`, and `SHA256SUMS`, and the downloads table of the release
     notes lists every package (copy the table of the previous notes and change the version);
   - [ ] `sha256sum -c SHA256SUMS` in a folder with all downloaded assets prints `OK` for each;
   - [ ] the job *Cross-simulator benchmark* is green without a gate warning, and
     `https://jouleon.github.io/jouleon/benchmark/` shows the report with the new version in its
     top bar (after the job *Publish the web demo*).

The tag must match `app/pubspec.yaml` of the pinned jouleon-app (a pre-release suffix such as `-beta` is ignored for the
check); otherwise the run stops in its first step. Fix the version, delete the tag and the
release, and start again.

## 4. Smoke test and publish (Lukas)

Download the packages from the release and test on real machines, not on the build runner:

**Windows (a standard user account without administrator rights, Windows 10 or 11):**
- [ ] MSI downloaded with a browser (so it carries the download mark): double-click.
      Unsigned release: SmartScreen shows "Windows protected your PC"; "More info" → "Run
      anyway" works as described in `docs/user/README.md` of jouleon-app. Signed release: the publisher is
      yours (*Properties → Digital Signatures* shows the signature with a timestamp). Then
      licence page, folder page; install into the default folder; no UAC prompt.
- [ ] Start from the Start menu; the window and task bar show the Jouleon icon.
- [ ] Update from the previous release: install the old MSI into a custom folder, then the new
      one; the new version is in the same folder, only one entry in *Installed apps*.
- [ ] Uninstall: program folder and Start-menu entry are gone.
- [ ] Zip: unpack, start `Jouleon.exe`.

**Linux (Ubuntu LTS and one other distribution, e.g. Fedora):**
- [ ] AppImage starts after `chmod +x`; with AppImageLauncher or Gear Lever it gets a menu entry
      with the Jouleon icon, and the running window is grouped under that icon.
- [ ] Tarball: unpack, start `./Jouleon`.

**Functions (on one Windows and one Linux machine):**
- [ ] Open each of the three examples on the start panel and calculate ("Calculate").
- [ ] Buck example in the modes "Switching cycle" and "Steady state": progress, waveforms,
      analytical comparison; "Cancel" stops a run.
- [ ] Parameter sweep over the load current.
- [ ] Field page: round wire, field map, R_ac(f) sweep, "Apply to project" into the buck
      example; recalculate.
- [ ] Export the PDF report; it opens and shows the version `X.Y.Z`.
- [ ] Save the project, close Jouleon, reopen it from "Recently opened"; open a project saved
      by the previous release.
- [ ] Settings → assistant: download Qwen2.5 1.5B, ask one example question; tool calls are
      listed. (Cloud only if a key is at hand.)
- [ ] Settings → datasheet import of one PDF datasheet; save a part to the own library.
- [ ] Settings → MCP server: start it, connect with the copied `claude mcp add` command, call one
      tool.
- [ ] MCP package: install `jouleon-mcp-X.Y.Z.mcpb` in Claude Desktop on Windows and program
      `jouleon` in Claude Code as described in the
      [guide](https://github.com/jouleon/jouleon/wiki/MCP-Server); ask for a new circuit and open the
      `*.jsch.json` in the app.
- [ ] Python wheel: `pip install jouleon-X.Y.Z-cp315-abi3-<platform>.whl`, then
      `python -c "import jouleon; print(jouleon.__version__)"` prints `X.Y.Z`.

**Publish:**
- [ ] Edit the release: untick *Set as a pre-release* for a plain version, tick *Set as the latest
      release*, save. Pre-release tags (`-alpha`, `-beta`) stay pre-releases.
- [ ] Close the GitHub milestone; mark the milestone done in `docs/roadmap.md` (next PR).

**If something is broken:** before publishing, delete the release and the tag (*Releases →
Delete*, *Tags → Delete*), fix it on `main` and start again with the same version. After
publishing, never move a tag: release a patch version `X.Y.Z+1` instead.

## 5. Windows code signing (optional, not used for v1.0.0)

**Decision (Lukas, 30.11.2026):** v1.0.0 ships **unsigned**; no paid certificate or signing
account for now. Distribution through the **Microsoft Store** (which signs the package itself) is
planned for 2027 once all features exist. The workflow keeps the signing steps: without secrets
they are skipped with a notice and cost nothing. Users verify downloads with `SHA256SUMS` and
confirm the SmartScreen prompt (`docs/user/README.md` of jouleon-app, section 1). This section stays as the
reference for when signing is wanted.

The Windows job signs every unsigned `.exe`/`.dll` of the build (so the zip and the MSI contain
signed files), then the MSI, with SHA-256 and an RFC 3161 timestamp, and verifies everything with
`signtool verify /pa`. Which method it uses depends on what is configured:

| Configured | Result |
|------------|--------|
| All six Azure secrets and variables | signed with Azure Artifact Signing |
| Both PFX secrets (and no Azure value) | signed with the PFX certificate |
| Nothing | **unsigned**, the run shows a notice and stays green |
| Only some Azure values, or one PFX secret | the run **fails** (half-configured) |

The timestamp keeps signatures valid after the certificate expires.

### Option A: Azure Artifact Signing (recommended)

Azure Artifact Signing (called *Trusted Signing* until 2025) is Microsoft's managed code-signing
service. Microsoft validates the publisher's identity, holds the keys, issues short-lived
certificates that chain to a root trusted by Windows, and builds SmartScreen reputation for the
validated identity. Cost: the *Basic* plan, about USD 10 per month (check the current price), plus
nothing else for a few releases per month.

**Eligibility for individuals.** Public-trust identity validation is available for organisations
and for **individual developers**, but only in the countries Microsoft lists. Check the current
list on Microsoft Learn ("Artifact Signing" → "Quickstart" / "Identity validation") before paying
for anything; if your country is not listed, use option B.

Steps (Azure portal, <https://portal.azure.com>):

1. **Subscription.** Create an Azure account with a pay-as-you-go subscription. Under
   *Subscriptions → <yours> → Resource providers*, register `Microsoft.CodeSigning`.
2. **Signing account.** *Create a resource → Artifact Signing Account*. Pick a resource group,
   a name (this is `AZURE_SIGNING_ACCOUNT`), a region and the *Basic* plan. The region decides the
   endpoint (`AZURE_SIGNING_ENDPOINT`):

   | Region | Endpoint |
   |--------|----------|
   | West Europe | `https://weu.codesigning.azure.net/` |
   | North Europe | `https://neu.codesigning.azure.net/` |
   | East US | `https://eus.codesigning.azure.net/` |
   | West US | `https://wus.codesigning.azure.net/` |
   | West US 2 | `https://wus2.codesigning.azure.net/` |
   | West Central US | `https://wcus.codesigning.azure.net/` |

   The account overview shows the exact *Account URI*; use that.
3. **Role for yourself.** On the signing account, *Access control (IAM) → Add role assignment →
   Artifact Signing Identity Verifier* (formerly *Trusted Signing Identity Verifier*) for your own
   user. Without it, the identity validation page is greyed out.
4. **Identity validation.** On the account: *Identity validations → New identity → Public →
   Individual*. Enter your legal name and address exactly as in your ID document. Microsoft's
   verification partner asks you to verify the ID document and a selfie. This takes from hours to
   a few days; the status changes to *Completed*.
5. **Certificate profile.** *Certificate profiles → Create → Public Trust*. Name it (this is
   `AZURE_SIGNING_PROFILE`) and select the completed identity validation. The publisher shown in
   Windows is the validated name.
6. **App registration for GitHub.** *Microsoft Entra ID → App registrations → New registration*
   (name e.g. `jouleon-release-signing`, single tenant). Note the *Directory (tenant) ID*
   (`AZURE_TENANT_ID`) and *Application (client) ID* (`AZURE_CLIENT_ID`). Under *Certificates &
   secrets → New client secret* create a secret and copy its **value** (`AZURE_CLIENT_SECRET`);
   note its expiry date (at most 24 months) in your calendar.
7. **Role for the app.** On the certificate profile (or the signing account), *Access control
   (IAM) → Add role assignment → Artifact Signing Certificate Profile Signer* (formerly *Trusted
   Signing Certificate Profile Signer*) → select the app registration.
8. **GitHub.** Repository *Settings → Secrets and variables → Actions*:

   | Kind | Name | Value |
   |------|------|-------|
   | Secret | `AZURE_TENANT_ID` | Directory (tenant) ID |
   | Secret | `AZURE_CLIENT_ID` | Application (client) ID |
   | Secret | `AZURE_CLIENT_SECRET` | client secret value |
   | Variable | `AZURE_SIGNING_ENDPOINT` | endpoint, e.g. `https://weu.codesigning.azure.net/` |
   | Variable | `AZURE_SIGNING_ACCOUNT` | signing account name |
   | Variable | `AZURE_SIGNING_PROFILE` | certificate profile name |

9. **Test.** *Actions → Release → Run workflow* on `main`. The Windows job must print
   `Windows signing: azure`, and *Verify signatures* must pass. Download the artifact and check
   *Properties → Digital Signatures* of `Jouleon.exe` and the MSI.

When the client secret expires, signing fails with an authentication error: create a new secret
(step 6) and replace `AZURE_CLIENT_SECRET`.

### Option B: PFX certificate (fallback)

For a code-signing certificate that exists as a `.pfx` file (PKCS #12 with the private key).
**Note:** since June 2023, public certificate authorities issue code-signing certificates only
with the private key on a hardware token or in a cloud HSM, so a new certificate from a CA can
usually **not** be exported as a PFX. Option B is therefore for an older certificate that is
still valid, or for testing the pipeline with a self-signed certificate (signtool's verification
then fails, because Windows does not trust it, so the run fails on *Verify signatures* by design).

1. Encode the file: `base64 -w0 jouleon-signing.pfx > pfx.b64` (Linux) or
   `[Convert]::ToBase64String([IO.File]::ReadAllBytes("jouleon-signing.pfx")) > pfx.b64`
   (PowerShell).
2. Repository secrets: `WINDOWS_PFX_BASE64` = content of `pfx.b64`, `WINDOWS_PFX_PASSWORD` = the
   PFX password. Delete `pfx.b64` afterwards.
3. Make sure no Azure secret or variable is set (Azure takes precedence when all are set; a
   partial Azure configuration fails the run).
4. Test as in option A, step 9; the job must print `Windows signing: pfx`.

The PFX is written to the runner's temporary folder only for the signing step and deleted
afterwards. Timestamps come from `http://timestamp.digicert.com`.

### SmartScreen

A signature removes "Unknown publisher", but SmartScreen can still warn for the first downloads
of a newly signed file until the publisher has built reputation. With Artifact Signing the
reputation belongs to the validated identity and carries over to later releases.

## 6. Android (Google Play)

The `android` job of the release workflow builds `jouleon-<version>-android.aab` (for Google
Play; arm64-v8a, armeabi-v7a, x86_64) and `jouleon-<version>-android.apk` (universal, for direct
installation from the GitHub release), checks that the Rust library needs no library Android
does not ship (`scripts/package/check-android.sh` of jouleon-app), and prints the signing certificate. The
versionCode comes from the version (`scripts/package/android-version-code.sh` of jouleon-app: 1.1.0 → 1010000).

Signing uses an **upload key** that costs nothing (no certificate authority involved). Google
Play keeps the actual app signing key (**Play App Signing**), so a lost upload key can be reset
through the Play Console. Without the secrets the job signs with a throw-away debug key and
prints a notice; such a build installs from the APK but Google Play rejects it.

### One-time setup (Lukas)

1. Create the upload key on your computer (JDK `keytool`, e.g. from Android Studio), keep the
   file and both passwords in your password manager:

   ```bash
   keytool -genkeypair -v -keystore jouleon-upload.jks -storetype JKS \
     -keyalg RSA -keysize 4096 -validity 10000 -alias upload \
     -dname "CN=Jouleon"
   base64 -w0 jouleon-upload.jks > jouleon-upload.jks.b64   # macOS: base64 -i jouleon-upload.jks
   ```

2. Add four repository secrets under *Settings → Secrets and variables → Actions*:

   | Secret | Value |
   |--------|-------|
   | `ANDROID_KEYSTORE_BASE64` | content of `jouleon-upload.jks.b64` |
   | `ANDROID_KEYSTORE_PASSWORD` | keystore password |
   | `ANDROID_KEY_ALIAS` | `upload` |
   | `ANDROID_KEY_PASSWORD` | key password (with a JKS store usually the same as the keystore password) |

   All four or none: a partial set fails the job.
3. Google Play entry and closed test: [docs/store/android/README.md](https://github.com/jouleon/jouleon-app/blob/main/docs/store/android/README.md) of jouleon-app.

Local release builds (in a checkout of jouleon-app) can use the same key through
`app/android/key.properties` (git-ignored):
`storeFile=/absolute/path/jouleon-upload.jks`, `storePassword=…`, `keyAlias=upload`,
`keyPassword=…`.

### Each release

- [ ] Release run green (tag or manual run); artifact `jouleon-<version>-android` contains the
      AAB and the APK; the log of *Package and check* shows the upload certificate, not
      `CN=Android Debug`.
- [ ] Install the APK on a phone (*Install unknown apps* allowed for the browser or file manager)
      and run the smoke test: open an example project, calculate, switch to another app during a
      transient run and back, save the project and export a PDF through the file dialog.
- [ ] Upload the AAB in the Play Console to the closed test track (later: production), with the
      English release notes of the version.

## 7. Not covered yet

- Windows code signing (section 5) and the Microsoft Store (planned 2027).
- macOS (signed and notarised DMG) and iOS return with milestone v4.0.0; the workflow has no
  Apple jobs until then.
- Upload to Google Play is manual (Play Console); no Play Developer API in the workflow.
- The Linux packages are not signed.
- Nothing is uploaded to PyPI; the wheels are attached to the GitHub release.
