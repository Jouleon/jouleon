# Strategie: Jouleon in mehrere Repositories der GitHub-Organisation Rievadt aufteilen

Stand: 12.12.2026. Auftrag von Lukas (12.12.2026): Jouleon in eine GitHub-Organisation
umwandeln, Kern, MCP, Oberfläche usw. als eigene Repositories mit Cargo-Paketen führen und ein
abschließendes Repository haben, das alles verbindet. Lukas (12.12.2026): Dafür die bestehende
Organisation **Rievadt** nehmen (Dach der App-Familie) statt einer neuen. Meilenstein
**v3.0.0 – Aufteilung in mehrere Repositories** (siehe [roadmap.md](../roadmap.md)); er
startet wie alle Meilensteine nach v2.13.0 nur, wenn Lukas ihn anstößt. Die Aufteilung ist ein
Major-Release, weil sich Bezugsweg und Struktur der Pakete ändern (Lukas, 12.12.2026). Die
Apple-Apps (bisher v3.0.0, on hold) heißen seitdem v4.0.0; der aktuelle Stand auf `main` ist 2.14.0.

Dieses Dokument ist der Plan. Es ändert noch nichts an Code, CI oder Repositories.

## Kurzfassung

- Bestehende **Organisation Rievadt** mit **neun Jouleon-Repositories**: acht Bausteine
  (`jouleon-*`) und ein **Dach-Repo `jouleon`**. Alle Jouleon-Repos tragen das Präfix
  `jouleon`, damit sie sich von den anderen Rievadt-Projekten abheben.
- Das heutige Repo `lki1354/Jouleon` wird **in die Organisation übertragen und bleibt das
  Dach-Repo**. Issues, PRs, Wiki, Releases, Meilensteine und Weiterleitungen bleiben erhalten.
  Die Bausteine werden mit `git filter-repo` samt Historie herausgelöst.
- Jeder Baustein ist ein **eigenständiges Cargo-Paket** mit eigener SemVer-Version. Erst
  **privat über Git-Tags** (kein Konto, keine Kosten), später **öffentlich auf crates.io**, sobald
  die Lizenzaufgaben (#256–#261) erledigt sind. Die Namen `jouleon`, `jouleon-core`,
  `jouleon-ai`, `jouleon-mcp`, `jouleon-fem2d` waren am 12.12.2026 auf crates.io frei.
- Das **Dach-Repo** hält die Produktversion (Tags `vX.Y.Z`, Releases, Roadmap, Meilensteine),
  pinnt die Bausteine auf genaue Versionen, führt die Ende-zu-Ende-Prüfung (Referenzfälle, xsim,
  Assistenten-Auswertung) und baut alle Pakete (Desktop, Android, Web, Python).
- Ein **GitHub Project** auf Organisationsebene („Jouleon Roadmap“) zeigt die Issues aller
  Repositories nach Meilenstein und Repo.
- Umsetzung in **sieben Schritten**, zuerst ohne Umzug im Monorepo (Schritt R0). Nach den
  unteren Bausteinen (R3) gibt es einen **Go/No-go-Punkt**: Wenn Verbund-Änderungen die Wellen
  zu sehr bremsen, bleiben die oberen Ebenen zusammen.
- Aufwand grob **5–7 Agenten-Tage** plus **etwa 1 Stunde Lukas** (Claude-App und Projekt-Ressourcen
  für die neuen Repos, Geheimnis, Abrechnung prüfen).

## 1. Ausgangslage

Ein Repository, ein Cargo-Workspace mit elf Crates in Gleichschritt-Version (`2.14.0`), dazu
die Flutter-App in `app/`. Abhängigkeiten (Stand `main` a2bf17d):

```
Ebene 0  jouleon-core
Ebene 1  jouleon-library   jouleon-fem2d   jouleon-surrogate      (je → core)
Ebene 2  jouleon-io        (→ core, library, fem2d, surrogate optional)
Ebene 3  jouleon-ai        (→ core, library, fem2d, io, surrogate)
Ebene 4  jouleon-llm (→ ai)   jouleon-mcp (→ ai, library)   jouleon-py (→ ai)
         jouleon-cli (→ ai, core, library, mcp, llm)   jouleon-ffi (→ core … ai, llm)
Ebene 5  app/ (Flutter, über flutter_rust_bridge → jouleon-ffi)
```

Der Graph ist kreisfrei, die Schichten sind sauber. Hindernisse für eine Aufteilung:

- **66 Pfadverweise über Crate-Grenzen** in Tests (`include_str!("../../jouleon-io/tests/data/…")`,
  `../../tests/reference`, `../../examples/…`). Sie brechen, sobald ein Crate allein steht.
- `jouleon-fem2d` wird als `path` statt als Workspace-Abhängigkeit eingebunden.
- Die App findet `jouleon-ffi` über relative Pfade in cargokit (`app/rust_builder/*`).
- Die Referenzfälle `tests/reference` laufen über `jouleon-ai`-Werkzeuge und die CLI, also über
  fast alle Ebenen.
- Große Meilensteine änderten bisher fast immer mehrere Ebenen gleichzeitig (v2.13.0: surrogate,
  io, ai, mcp, cli, ffi, app). Genau diese Arbeit wird nach der Aufteilung teurer (Abschnitt 7).

## 2. Ziel-Aufteilung

| Repository | Inhalt (Crates, Ordner) | hängt ab von | Liefert | Agenten-Rolle |
|---|---|---|---|---|
| `jouleon-core` | `jouleon-core` | – | Crate | core-solver |
| `jouleon-fem2d` | `jouleon-fem2d` | core | Crate | fem2d |
| `jouleon-library` | `jouleon-library`, Bauteildaten mit Quellen | core | Crate | library-io |
| `jouleon-io` | `jouleon-io`, `jouleon-surrogate`, Projektformat-Doku | core, library, fem2d | 2 Crates | library-io |
| `jouleon-ai` | `jouleon-ai` (Werkzeug-Definitionen = MCP-Vertrag), `jouleon-llm`, `tests/assistant` | core … io | 2 Crates | interfaces |
| `jouleon-mcp` | `jouleon-mcp` | ai, library | Crate (Bibliothek + Server) | interfaces |
| `jouleon-python` | `jouleon-py`, `examples/python` | ai | Crate, Wheels werden im Dach gebaut | interfaces |
| `jouleon-app` | `app/` (Flutter), `jouleon-ffi`, `docs/user`, Store-Texte | alle bis ai, llm | App-Quellen | flutter-app |
| **`jouleon`** (Dach) | `jouleon-cli`, `tests/reference`, `tests/oracle`, `benchmarks/xsim`, `examples/`, `docs/` (Strategie, Roadmap, Agenten, Releases, Wiki), Release- und Pages-Workflow | alle (gepinnt) | Produkt-Releases, `cargo install jouleon-cli` | integrator, physics-verifier, task-planner, test-engineer |

Dazu ein Repo **`jouleon-ci`** mit **wiederverwendbaren Workflows** (`workflow_call`) für
fmt/clippy/test, cargo-deny, MSRV und Android-/WASM-Build-Check sowie den gemeinsamen Issue- und
PR-Vorlagen, `CONTRIBUTING.md` und CLA-Hinweis, die ein Skript in jedes Jouleon-Repo kopiert.
Das Organisations-Repo `.github` von Rievadt wird bewusst **nicht** benutzt: Seine Vorlagen
gälten für alle Rievadt-Repos, auch für die anderen Apps.
`LICENSE` (AGPL-3.0-or-later) und `LICENSING.md` liegen in jedem Repo selbst.

Warum diese Schnitte:

- **Eine Rolle, ein Repo** (bis auf library-io und interfaces): Die Zuständigkeiten aus
  `docs/agents/` werden zu Repo-Grenzen, Pfad-Konflikte zwischen parallelen Agenten fallen weg.
- `jouleon-surrogate` gehört zu `jouleon-io`, weil nur Sweeps und Optimierer es nutzen; so bleibt
  die schwere `burn`-Abhängigkeit aus Kern und App-CI heraus, wo sie nicht gebraucht wird.
- `jouleon-llm` gehört zu `jouleon-ai`, weil beide nur zusammen getestet werden (Werkzeugsatz und
  Modell-Auswertung).
- `jouleon-ffi` gehört zur App: Die generierte Dart-API hängt an `api.rs`, beide ändern sich
  immer zusammen.
- Die **CLI im Dach**, weil sie alle Bausteine verbindet und die Referenzfälle mit `jouleon check`
  prüft. Das Dach ist damit auch ein echtes Cargo-Paket (`jouleon-cli`).

**Nicht** aufgeteilt werden die Referenzfälle: Sie sind die physikalische Ende-zu-Ende-Prüfung
und laufen im Dach gegen genau die gepinnten Versionen. Die Verifikationstests je Crate
(`#[cfg(test)]`, `crates/<crate>/tests/`) ziehen mit ihrem Crate um.

## 3. Cargo-Pakete und Versionen

### 3.1 Versionen

- **Produktversion** `vX.Y.Z` bleibt im Dach: Tags, Releases, App-Version (`pubspec.yaml`),
  Meilensteine. Für Nutzer ändert sich nichts.
- **Crates** bekommen beim Umzug alle die Version `3.0.0` und laufen danach **unabhängig nach
  SemVer**. Bruch der öffentlichen API = Major-Sprung des Crates; `cargo-semver-checks` im CI
  verhindert vergessene Sprünge. Das ersetzt die heutige Regel „Umbenennung im Kern braucht eine
  API-Change-Aufgabe“ durch eine maschinell geprüfte.
- Das Dach pinnt jedes Crate mit `=x.y.z`. Aus diesen Pins entsteht beim Release eine
  **Kompatibilitätstabelle** (`docs/releases/<tag>.md`: Produktversion → Crate-Versionen).
- Projektformat-Version bleibt in `jouleon-io` (Format 13 …); ein neues Format ist dort ein
  Minor- oder Major-Sprung je nach Lesbarkeit alter Dateien (keine Abwärtskompatibilität nötig,
  Entscheidung Lukas 01.12.2026).

### 3.2 Bezugsweg der Pakete

| Stufe | Weg | Wann | Aufwand |
|---|---|---|---|
| **A (empfohlen zum Start)** | Git-Abhängigkeiten auf Tags privater Repos | ab R3 | CI braucht ein Lese-Token der Organisation |
| **B** | crates.io (öffentlich) | nach den Lizenzaufgaben #256–#261 und der Entscheidung, die Quellen zu veröffentlichen | Trusted Publishing aus GitHub Actions, kein dauerhafter Token |
| (nicht empfohlen) | eigene Registry (Kellnr selbst gehostet, Cloudsmith) | – | Betrieb oder Kosten ohne Nutzen gegenüber A |

Cargo erlaubt Git **und** Version in einer Zeile; lokal und im CI gilt der Git-Tag, beim
späteren Veröffentlichen auf crates.io die Version. Der Wechsel von A nach B ist damit eine
Ein-Zeilen-Änderung je Abhängigkeit:

```toml
[workspace.dependencies]
jouleon-core = { git = "https://github.com/Rievadt/jouleon-core", tag = "v3.0.0", version = "3.0.0" }
```

Für Stufe A bekommt die Organisation ein Geheimnis `JOULEON_DEPS_TOKEN`, freigegeben nur für die
Jouleon-Repos (fein granularer Token nur „Contents: read“ auf die `jouleon*`-Repos, oder Token einer GitHub-App über
`actions/create-github-app-token`). Die gemeinsamen Workflows setzen
`CARGO_NET_GIT_FETCH_WITH_CLI=true` und `git config url."https://x-access-token:…@github.com/".insteadOf`.

Hinweis zu Stufe B: Ein Paket auf crates.io ist öffentlich und dauerhaft (nur „yank“, kein
Löschen). Darum erst nach der Lizenzentscheidung und mit CLA in jedem Repo.

### 3.3 Veröffentlichen und Hochziehen

- Jedes Baustein-Repo nutzt **release-plz** (MIT/Apache-2.0): Es pflegt `CHANGELOG.md`, schlägt
  den Versionssprung per Release-PR vor und setzt nach dem Merge den Tag (Stufe A) bzw.
  veröffentlicht (Stufe B).
- Nach einem Tag meldet das Repo per `repository_dispatch` an die abhängigen Repos und das Dach.
  Dort öffnet ein kleiner Workflow einen **Bump-PR** (neue Version eintragen, `cargo update -p`),
  dessen CI die Verträglichkeit prüft. Für crates.io (Stufe B) kann das Dependabot übernehmen.
- Reihenfolge eines Hochzugs folgt den Ebenen aus Abschnitt 1: core → library/fem2d → io → ai →
  mcp/python/app → Dach.

## 4. Das Dach-Repo `jouleon`

Aufgaben:

1. **Produkt:** Tags, Releases, Release Notes, Roadmap, `milestones.json`, Wiki-Quelle
   `docs/wiki/`, Web-Demo auf GitHub Pages.
2. **Verbindung:** ein Cargo-Workspace mit `jouleon-cli` und den Pins aller Bausteine; die
   Release-Pipeline holt `jouleon-app` am gepinnten Tag und baut daraus Windows, Linux, Android
   und Web, dazu die Wheels aus `jouleon-python`. `release.yml` zieht dafür fast unverändert um.
3. **Prüfung:** `jouleon check tests/reference`, Python-Orakel, xsim-Benchmark und
   Assistenten-Auswertung laufen auf jedem Bump-PR und auf `main`. Ein Release ist nur möglich,
   wenn diese Prüfung auf genau den gepinnten Versionen grün war.
4. **Steuerung:** `AGENTS.md`, `docs/agents/` (Rollen, Backlog-Regeln, Physik-Review) und
   `docs/strategy.md` gelten für alle Repos; jedes Baustein-Repo hat eine kurze eigene
   `AGENTS.md`, die darauf verweist und die Regeln seines Bereichs enthält.
5. **Lokale Arbeit über mehrere Repos:** `scripts/workspace.sh` klont alle Repos nebeneinander
   und schreibt eine `.cargo/config.toml` mit `[patch."https://github.com/Rievadt/jouleon-core"]
   jouleon-core = { path = "../jouleon-core" }` usw. Damit baut und testet man eine
   Verbund-Änderung lokal wie heute im Monorepo; `scripts/check-all.sh` ruft `check.sh` in allen
   Repos auf. Git-Submodule werden bewusst **nicht** verwendet (losgelöste HEADs, doppelte
   Pflege der Pins).

## 5. Organisation Rievadt und Project

- **Organisation:** die bestehende Organisation Rievadt; nichts neu anzulegen. Optional ein Team
  „jouleon“, falls später weitere Personen nur an Jouleon mitarbeiten.
- **Abrechnung:** Jouleon nutzt dann das Actions-Kontingent von Rievadt, nicht mehr das des
  persönlichen Kontos, und teilt es mit den anderen Rievadt-Repos. Vor dem Umzug Plan und
  Freiminuten für private Repos in den Billing-Einstellungen von Rievadt prüfen; öffentliche Repos
  (Stufe B) haben unbegrenzte Standard-Runner-Minuten.
- **Claude:** Claude-GitHub-App auf Rievadt für die Jouleon-Repos freigeben (falls sie dort schon
  mit „ausgewählte Repos“ läuft, die neuen Repos hinzufügen); im
  Claude-Projekt die neuen Repos als Ressourcen eintragen, sonst erreichen Cloud-Sitzungen sie
  nicht.
- **GitHub Project „Jouleon Roadmap“** (Projects v2, in Rievadt): alle Issues der Jouleon-Repos
  (automatisch hinzufügen per Filter `repo:Rievadt/jouleon*`),
  Ansichten *Roadmap* (Zeitachse aus den Meilenstein-Daten), *Board nach Status* und *Tabelle
  nach Repo*. Meilensteine bleiben im Dach; Issues in Baustein-Repos bekommen ein Feld
  „Meilenstein“ im Project, weil GitHub-Meilensteine nicht repo-übergreifend sind.
- **Labels** (`agent-task`, `role:*`, `status:*`, `phase:*`, `ci:full`, `cross-repo`) über ein
  Skript in allen Jouleon-Repos gleich anlegen, nicht als Organisations-Standard.

## 6. Umsetzung in Schritten

Jeder Schritt ist ein Issue im Meilenstein v3.0.0. Bis einschließlich R2 bleibt alles in einem
Repo und lässt sich ohne Aufwand zurücknehmen.

| Schritt | Inhalt | Fertig, wenn | Wer |
|---|---|---|---|
| **R0 – Vorbereitung im Monorepo** | Alle 66 Pfadverweise über Crate-Grenzen auflösen (Testdaten ins Crate kopieren oder Tests ins Dach verschieben); `jouleon-fem2d` als Workspace-Abhängigkeit; Paket-Metadaten (`description`, `readme`, `keywords`, `categories`) und README je Crate; Workspace-Abhängigkeiten mit `version`; `cargo-semver-checks`-Basis; cargokit-Pfad der App als eine Variable | `cargo package --workspace` und `cargo publish --dry-run --workspace` grün; `check.sh` grün; kein Crate liest Dateien außerhalb seines Ordners | Agent (integrator) |
| **R1 – Rievadt vorbereiten und Entscheidungen** | Abrechnung von Rievadt prüfen, Claude-App für Jouleon-Repos, Projekt-Ressourcen, `JOULEON_DEPS_TOKEN` (nur Jouleon-Repos); Entscheidung Stufe A/B | Cloud-Sitzung kann ein Test-Repo `Rievadt/jouleon-…` lesen | **Lukas** (~1 h), Anleitung im Issue |
| **R2 – Dach übertragen, `jouleon-ci`** | `lki1354/Jouleon` → `Rievadt/jouleon` übertragen; Repo `jouleon-ci` mit Vorlagen und wiederverwendbaren Workflows; Labels; Org-Project anlegen | Weiterleitungen funktionieren, CI läuft im neuen Ort grün, Wiki-Sync und Meilenstein-Sync laufen | Lukas (Übertragung, 1 Klick) + Agent |
| **R3 – Untere Ebene** | `jouleon-core`, `jouleon-fem2d`, `jouleon-library` mit Historie herauslösen, CI über gemeinsame Workflows, release-plz, Tag `v3.0.0`; Dach auf Git-Tags umstellen, Ordner im Dach löschen; `scripts/workspace.sh` | Dach baut nur aus den neuen Repos, alle Referenzfälle grün, Android-/WASM-Check des Kerns im Kern-Repo grün | Agent |
| **Go/No-go** | Messen über eine Welle: Anzahl Verbund-PRs, Durchlaufzeit, Actions-Minuten gegenüber vorher | Lukas entscheidet: weiter mit R4 oder obere Ebenen im Dach lassen | Lukas |
| **R4 – Mittlere und obere Ebene** | `jouleon-io` (+ surrogate), `jouleon-ai` (+ llm, `tests/assistant`), `jouleon-mcp`, `jouleon-python` | wie R3; MCP-Server und Wheels aus dem Dach-Release funktionieren | Agent |
| **R5 – App** | `jouleon-app` mit `app/` und `jouleon-ffi`; cargokit und frb-Codegen auf das eigene Repo; Release-Workflow im Dach baut die App am gepinnten Tag | Release-Probelauf (`workflow_dispatch`) erzeugt dieselben Pakete wie v2.14.x; Web-Demo läuft | Agent |
| **R6 – Abschluss** | Offene Issues per Übertragung in die Baustein-Repos verschieben; `AGENTS.md`, `docs/agents/`, `docs/strategy.md` §4.1, `docs/development.md`, Wiki und Projekt-Gedächtnis anpassen; Kompatibilitätstabelle im Release; erstes Release v3.0.0 aus dem Verbund | Release v3.0.0 mit Pins veröffentlicht; ein Beispiel-Agent erledigt eine Ein-Repo-Aufgabe und eine Verbund-Aufgabe nach neuer Anleitung | Agent, Tag durch Lukas |

Historie: `git filter-repo --path crates/jouleon-core/ --path-rename crates/jouleon-core/:` (und
entsprechend je Baustein) erhält Commits und Autoren. Die `Implemented-by`-Trailer bleiben
dadurch erhalten.

## 7. Arbeitsweise nach der Aufteilung

- **Ein-Repo-Aufgabe** (der Normalfall für Physik in core/fem2d, Bibliothek, UI): wie heute,
  ein Branch, ein PR, im jeweiligen Repo.
- **Verbund-Aufgabe** (neues Feature quer durch die Ebenen): gleicher Branch-Name in allen
  beteiligten Repos, Label `cross-repo`, PR-Beschreibung verlinkt die anderen PRs. Untere PRs
  verweisen zwischenzeitlich mit `rev = "<sha>"` auf den Branch darüber; der Integrator merged
  von unten nach oben, taggt und stellt die oberen PRs auf Tags um, bevor sie gemerged werden.
- **Verträge** werden zu Versionen: öffentliche Kern-API (SemVer + `cargo-semver-checks`),
  `jouleon-ai::tools` (Werkzeug-Namen und Schemas: Major-Sprung bei Änderung), `jouleon-ffi`
  `api.rs` (nur im App-Repo), Projektformat (in `jouleon-io`).
- **Physik-Review** bleibt Pflicht für PRs in core, fem2d, library und io; die Ende-zu-Ende-
  Referenzfälle im Dach sind das letzte Tor vor einem Release.
- **CI:** Jedes Baustein-Repo prüft nur sich selbst (Linux), Windows nur im App-Repo auf `main`
  und im Dach-Release. Eine Änderung nur im Kern kostet damit weniger Minuten als heute der
  ganze Workspace. Eine Verbund-Änderung kostet mehr (CI in jedem beteiligten Repo plus Bump-PRs).

## 8. Abwägung

| Gewinnt | Verliert |
|---|---|
| Kern, FEM und MCP als eigenständige Pakete nutzbar (auch für das NILM-Feldlabor, Python-Nutzer, fremde Werkzeuge) | Querschnitts-Features brauchen mehrere PRs in fester Reihenfolge |
| Klare Grenzen je Agenten-Rolle, weniger Konflikte bei parallelen Wellen | Versionspflege und Bump-PRs (teilweise automatisiert) |
| Kleinere, schnellere CI für Ein-Repo-Änderungen | Mehr Einrichtung: 9 Repos, Geheimnisse, gemeinsame Workflows |
| Maschinell geprüfte API-Verträge (SemVer) statt Konvention | Cloud-Sitzungen brauchen alle Repos als Ressourcen; lokal ein Skript für den Verbund |
| Spätere Veröffentlichung einzelner Teile (z. B. nur der Kern) möglich | Issues und Meilensteine verteilen sich (Project gleicht das aus) |

Die Alternative „Monorepo behalten, Crates trotzdem veröffentlichen“ erreicht den Paket-Teil
schon mit R0 allein. Darum ist R0 in jedem Fall nützlich, und der Go/No-go-Punkt nach R3 hält
die Rücknahme billig.

## 9. Risiken

| Risiko | Gegenmaßnahme |
|---|---|
| Wellen werden langsamer, weil fast jedes Feature mehrere Ebenen berührt | Go/No-go nach R3; obere Ebenen (ai, mcp, python, cli) notfalls gemeinsam im Dach lassen |
| Private Git-Abhängigkeiten scheitern im CI an der Anmeldung | Gemeinsamer Workflow setzt Token und `insteadOf` an einer Stelle; Probe in R3 vor dem Löschen der Ordner |
| Cloud-Sitzungen erreichen die neuen Repos nicht (Proxy-Bindung an konfigurierte Repos) | R1: Repos im Claude-Projekt eintragen, Probe-Lesezugriff als Abnahmekriterium |
| flutter_rust_bridge-Codegen und cargokit erwarten das Monorepo-Layout | `jouleon-ffi` zieht mit der App um; Pfade in R0 auf eine Variable reduziert |
| Release-Pipeline bricht beim Umzug | Probelauf per `workflow_dispatch` in R5 vor dem ersten Tag; alter Workflow bleibt bis dahin |
| Jouleon-CI verbraucht das Actions-Kontingent der anderen Rievadt-Apps | Ausgaben-Limit in Rievadt setzen; Jouleon-CI bleibt Linux-only auf PRs (wie heute) |
| Org-weite Einstellungen (Vorlagen, Labels, Regeln) treffen fremde Repos | Alles Jouleon-Spezifische in `jouleon-ci` und per Skript nur in `jouleon*`-Repos; Regelsätze auf `jouleon*` beschränken |

## 10. Offene Entscheidungen für Lukas

1. ✅ Organisation: bestehende Organisation Rievadt (Lukas, 12.12.2026).
2. Stufe A (privat, Git-Tags) zum Start, Stufe B (crates.io) erst nach den Lizenzaufgaben –
   Empfehlung: so.
3. Start des Meilensteins und Go/No-go nach R3.
