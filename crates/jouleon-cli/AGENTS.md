# jouleon-cli – agent notes

Owner role: `interfaces` · Full instructions: [docs/agents/implementation/interfaces.md](../../docs/agents/implementation/interfaces.md)

- Subcommands call library functions; human output by default, `--json` for scripts.
- Exit codes: 0 ok, 1 check failure, 2 usage error. `jouleon check` (P1-VER-01) is the CI runner for reference cases.

Repository-wide rules: [AGENTS.md](../../AGENTS.md).
