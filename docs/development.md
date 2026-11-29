# Entwicklung

## Aufbau

```
Cargo.toml            Rust-Workspace
crates/
  jouleon-core/       Solver (Knotenanalyse), Verlustmodelle, Foster-Modelle, T_j-Kopplung
  jouleon-library/    Bauteil-Bibliothek (Phase 0: generische Beispielteile, keine echten Datenblätter)
  jouleon-io/         Projektformat .jouleon (JSON, versioniert)
  jouleon-ai/         gemeinsame Werkzeuge für KI-Assistent und MCP, LLM-Schnittstelle
  jouleon-mcp/        MCP-Server (stdio)
  jouleon-ffi/        schmale API für die Flutter-App (flutter_rust_bridge)
  jouleon-cli/        Kommandozeile `jouleon`
  jouleon-py/         Python-Paket (PyO3 + maturin)
app/                  Flutter-App, siehe app/README.md
tests/reference/      Referenzfälle zur Validierung
docs/strategy.md      Implementierungsstrategie
```

## Rust-Kern

```bash
cargo test                       # alle Tests
cargo clippy --all-targets -- -D warnings
cargo run -p jouleon-cli -- components
cargo run -p jouleon-cli -- buck --v-in 48 --v-out 12 --i-out 20 --i-ripple 4 --f-sw 200e3 --t-ambient 40
```

## MCP-Server

```bash
cargo build --release -p jouleon-cli
```

Eintrag für Claude Desktop (`claude_desktop_config.json`) oder Claude Code (`.mcp.json`):

```json
{
  "mcpServers": {
    "jouleon": { "command": "/pfad/zu/target/release/jouleon", "args": ["mcp"] }
  }
}
```

Werkzeuge: `list_components`, `buck_losses`. Phase 0 implementiert den nötigen MCP-Teil
selbst (JSON-RPC über stdio); in Phase 3 folgt der Wechsel auf das offizielle Rust-SDK `rmcp`
mit HTTP-Transport, Ressourcen und Prompts.

## Python

```bash
pip install maturin pytest
cd crates/jouleon-py && maturin develop --release && pytest
python -c "import jouleon; print(jouleon.buck_losses(v_in=48, v_out=12, i_out=20, i_ripple=4, f_sw=200e3, high_side='example-si-100v', low_side='example-si-100v', r_th_case_ambient=2.0)['total_w'])"
```

Das Paket bietet jedes Werkzeug aus `jouleon_ai::tools` als Funktion mit gleichem Namen und
gleichen Argumenten an (`jouleon.tools()`, `jouleon.call(name, ...)`), siehe
[crates/jouleon-py/README.md](../crates/jouleon-py/README.md).

Beispiele mit Claude Code (MCP) und Python-Skripte: [examples/README.md](../examples/README.md).

## Flutter-App

Siehe [app/README.md](../app/README.md). Die Plattform-Ordner und der generierte
Brücken-Code entstehen einmalig mit `flutter create` und `flutter_rust_bridge_codegen`.

### Desktop-Pakete

Der Workflow `.github/workflows/release.yml` baut die Desktop-Pakete. Er läuft nur bei einem
Tag `v*` (z. B. `v0.1.0`) oder von Hand (Actions → Release → *Run workflow*), nicht bei Push
oder Pull Request. Die Pakete liegen danach als Artefakte am Workflow-Lauf; bei einem Tag hängt
er sie zusätzlich an ein GitHub-Release: Tags mit Pre-release-Zusatz (`v0.1.0-alpha`) werden
sofort als Pre-release veröffentlicht, reine Versions-Tags (`v1.0.0`) als **Entwurf**, den Lukas
von Hand veröffentlicht.
Der Tag muss zu `version:` in `app/pubspec.yaml` passen, sonst bricht der Lauf ab. Ein
Pre-release-Zusatz im Tag (`v0.1.0-alpha`, `v0.3.0-beta.1`) zählt dabei nicht; die Pakete tragen
immer die pubspec-Version. Release Notes liegen unter `docs/releases/<tag>.md`.

Lokal (jeweils auf dem Zielbetriebssystem, Voraussetzungen wie in `app/README.md`):

```bash
cd app && flutter pub get && flutter build linux --release && cd ..   # bzw. windows / macos
scripts/package/smoke-linux.sh          # nur Linux: startet die App unter xvfb-run (Paket xvfb)
scripts/package/package.sh linux        # bzw. windows (Git Bash) / macos
```

Ergebnis in `app/build/dist/`:

| Plattform | Datei | Inhalt |
|-----------|-------|--------|
| Linux | `jouleon-<version>-linux-x64.tar.gz` | Bundle-Ordner, Start mit `./Jouleon` (braucht GTK 3) |
| Windows | `jouleon-<version>-windows-x64.zip` | Ordner mit `Jouleon.exe` und `jouleon_ffi.dll` |
| macOS | `jouleon-<version>-macos.dmg` | `Jouleon.app` (universal) zum Ziehen nach *Programme* |

Die Pakete sind **nicht signiert und nicht notarisiert**: Windows SmartScreen und macOS
Gatekeeper warnen beim ersten Start (macOS: Rechtsklick → *Öffnen*). Signieren (Windows
Authenticode, Apple Developer ID) und Notarisieren sind eine eigene Folgeaufgabe und brauchen
Lukas' Zertifikate als Repository-Secrets. Ein AppImage für Linux ist ebenfalls eine Folgeaufgabe.

## Arbeit mit mehreren Agenten

Regeln für Coding-Agenten stehen in [AGENTS.md](../AGENTS.md) (Claude Code liest sie über
`CLAUDE.md`). Rollen, Zuständigkeiten, Ablauf und Backlog: [docs/agents/README.md](agents/README.md).
Prüfschritt vor jeder Übergabe:

```bash
scripts/check.sh            # fmt, clippy, alle Tests inkl. Referenzfälle in tests/reference/
```
