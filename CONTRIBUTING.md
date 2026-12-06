# Contributing to Jouleon

Contributions are welcome: bug reports, reference cases, documentation and code.

## Licence of contributions

Jouleon is dual-licensed under the GNU AGPL v3 or later and a commercial licence
([LICENSING.md](LICENSING.md)). So that both stay possible, every contributor accepts the
[Contributor Licence Agreement](CLA.md) once before the first pull request is merged. You keep
the copyright in your work.

To accept it, add this sentence to your first pull request description, or as a comment on it:

> I have read the Jouleon Contributor Licence Agreement (CLA.md, version 1.0) and I agree to it.

A sign-off (`git commit -s`, DCO) alone is not enough, because it does not cover the commercial
licence.

## How to contribute

- Development setup and build commands: [docs/development.md](docs/development.md) (German).
- Rules for code, units, tests and physics verification: [AGENTS.md](AGENTS.md). They apply to
  human contributors as well.
- Run `scripts/check.sh` before opening a pull request and fill in the pull request template.
- New dependencies must have a permissive licence (MIT, Apache-2.0, BSD, ISC, Zlib or similar).
  Copyleft libraries (GPL, LGPL, AGPL) cannot be linked, because they would prevent the
  commercial licence.
