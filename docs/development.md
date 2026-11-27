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
pip install maturin
cd crates/jouleon-py && maturin develop
python -c "import jouleon; print(jouleon.buck_losses(48, 12, 20, 200e3, i_ripple=4))"
```

## Flutter-App

Siehe [app/README.md](../app/README.md). Die Plattform-Ordner und der generierte
Brücken-Code entstehen einmalig mit `flutter create` und `flutter_rust_bridge_codegen`.

## Arbeit mit mehreren Agenten

Regeln für Coding-Agenten stehen in [AGENTS.md](../AGENTS.md) (Claude Code liest sie über
`CLAUDE.md`). Rollen, Zuständigkeiten, Ablauf und Backlog: [docs/agents/README.md](agents/README.md).
Prüfschritt vor jeder Übergabe:

```bash
scripts/check.sh            # fmt, clippy, alle Tests inkl. Referenzfälle in tests/reference/
```
