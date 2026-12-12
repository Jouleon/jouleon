# Jouleon – Zeitplan und Meilensteine

Stand: 12.12.2026. Dieses Dokument ist der Zeitplan zur Roadmap in
[strategy.md §11](strategy.md#11-roadmap). Die Meilensteine gibt es zusätzlich als
[GitHub Milestones](https://github.com/lki1354/Jouleon/milestones) mit Fälligkeitsdatum; sie
werden aus [roadmap/milestones.json](roadmap/milestones.json) erzeugt
(Workflow `.github/workflows/roadmap.yml`, läuft bei jeder Änderung der Datei auf `main`).
Wer einen Termin verschiebt, ändert ihn hier **und** in `milestones.json`.

## Überblick

```mermaid
gantt
    title Jouleon Roadmap
    dateFormat YYYY-MM-DD
    axisFormat %d.%m.
    tickInterval 1week

    section Erledigt
    Phasen 0–4 + FEM-Kern (Phase 5 Teil 1)  :done, p04, 2026-11-27, 2026-11-29
    v0.1.0-alpha                            :milestone, crit, m01, 2026-11-29, 0d

    section Desktop
    Phase-4-Nacharbeit + Phase 5 Rest       :done, p5, 2026-11-29, 2026-11-29
    v0.2.0-alpha                            :milestone, done, m02, 2026-11-29, 0d
    Beta-Umsetzung (Installer, Onboarding)  :done, beta1, 2026-11-29, 2026-11-29
    Desktop-Beta Praxistest, Bugfixes       :beta, 2026-12-07, 2026-12-13
    v0.3.0-beta Desktop-Beta                :milestone, m03, 2026-12-13, 0d
    Phase 6 Lokale KI (Umsetzung)           :done, p6, 2026-11-30, 2026-11-30
    Phase 6 Modell-Test, Praxistest         :p6t, 2026-12-14, 2026-12-23
    v0.4.0-beta Lokale KI                   :milestone, m04, 2026-12-23, 0d
    Feiertage (wenig Kapazität)             :hol, 2026-12-24, 2027-01-06
    Release-Härtung                         :rc, 2027-01-07, 2027-01-15
    v1.0.0 Desktop-App fertig               :milestone, crit, m10, 2027-01-15, 0d

    section Mobile
    Android: Mobile-UI, Play-Store-Build    :and, 2027-01-18, 2027-02-05
    v1.1.0 Android-App fertig               :milestone, crit, m11, 2027-02-05, 0d
    Play-Store geschlossener Test (14 Tage) :play, 2027-02-05, 2027-02-19

    section Ausbau
    2D-Feld Ausbau (F5/F6, Feldbilder)      :done, f56, 2026-12-01, 2026-12-01
    v1.2.0 2D-Feld ausgebaut                :milestone, m12, 2027-03-05, 0d
    Phase 8 Ausbau (Umsetzung)              :done, p8, 2026-12-01, 2026-12-01
    v2.0.0 Ausbau                           :milestone, m20, 2027-05-28, 0d
    v2.1.0 Schaltplan im Projekt            :milestone, done, m21, 2026-12-01, 0d
    v2.2.0 Bauteile und Thermik             :milestone, done, m22, 2026-12-01, 0d
    Zweisprachigkeit + Wandlervorlagen      :v23, 2026-12-02, 2026-12-11
    v2.3.0 Zweisprachigkeit und Vorlagen    :milestone, m23, 2026-12-11, 0d
    Kernel-Performance (K1–K6)              :v24, 2026-12-14, 2026-12-20
    v2.4.0 Kernel-Performance               :milestone, m24, 2026-12-20, 0d
    v2.5.0 Web-Demo                         :milestone, done, m25, 2026-12-07, 0d
    v2.6.0 Plot für Simulationsergebnisse   :milestone, done, m26, 2026-12-07, 0d

    section Lücken schließen (Plan 07.12.2026)
    v2.7.0 Warnungen und Absicherung        :milestone, done, m27, 2026-12-07, 0d
    v2.8.0 Android-Gleichstand              :milestone, done, m28, 2026-12-07, 0d
    v2.9.0 2D-Feld in der App vollständig   :milestone, done, m29, 2026-12-08, 0d
    v2.10.0 Magnetik und Lebensdauer        :milestone, done, m210, 2026-12-08, 0d
    v2.11.0 Schaltplan und Wandlermodelle   :milestone, done, m211, 2026-12-08, 0d
    v2.12.0 Lokale KI Qualität              :milestone, done, m212, 2026-12-09, 0d
    v2.13.0 Parallele Sweeps und Surrogate  :milestone, done, m213, 2026-12-10, 0d

    section Organisation (Plan 12.12.2026, Start durch Lukas)
    R0 Crates paketierbar, R1–R2 Organisation :mr1, 2027-01-07, 2027-01-15
    Go/No-go nach R3 (core, fem2d, library)   :milestone, mrg, 2027-01-20, 0d
    R4–R6 io, ai, mcp, python, app, Abschluss :mr2, 2027-01-20, 2027-01-29
    v3.0.0 Aufteilung in mehrere Repositories :milestone, m300, 2027-01-29, 0d
```

**On hold (Entscheidung Lukas, 01.12.2026):** v4.0.0 (Apple-Apps) und der Meilenstein
*Windows-Signierung und Microsoft Store* haben keinen Termin und stehen nicht im Zeitplan. Beide
startet nur Lukas manuell; kein Agent und kein Koordinator beginnt sie von sich aus, auch nicht
als „nächste Phase“ nach einem abgeschlossenen Meilenstein. Auf Wunsch von Lukas folgt nach Android (v1.1.0)
der 2D-Feld-Ausbau als v1.2.0; die Apple-Apps (macOS + iOS) kommen ganz am Schluss als v4.0.0,
nach v2.0.0.

## Meilensteine

| Meilenstein | Termin | Inhalt | Fertig, wenn |
|-------------|--------|--------|--------------|
| **v0.1.0-alpha – Alpha** | 29.11.2026 ✅ | Phasen 0–4, FEM-Kern F1–F4 | Pre-release mit Desktop-Paketen und Python-Wheels auf GitHub |
| **v0.2.0-alpha – Phase 4/5 abrunden** | 06.12.2026 ✅ (29.11.) | Nacharbeit aus #132; Phase 5 Rest: Feldbilder in der App, Kopplung R_ac/L/C aus `jouleon-fem2d` in Verlust- und Thermomodell, FEM-Werkzeuge im App-Projekt | Alle Phase-4/5-Issues geschlossen, Referenzfälle aktiv |
| **v0.3.0-beta – Desktop-Beta** | 13.12.2026 (Umsetzung ✅ 29.11., Praxistest offen) | Designfragen aus #100, Praxistest durch Lukas, Bugfixes, Installer (MSI, AppImage), Hilfe/Onboarding in der App, erste Messdaten-Validierung (falls Daten vorhanden) | Lukas kann ein reales Projekt ohne CLI durchrechnen |
| **v0.4.0-beta – Lokale KI** | 23.12.2026 (Umsetzung ✅ 30.11., Modell-Test offen) | Phase 6: llama.cpp-Assistent über `jouleon-ai`-Werkzeuge, Datenblatt-Import mit Bestätigung, Cloud-Opt-in (Issues #158–#163; Release Notes `docs/releases/v0.4.0-beta.md`) | Assistent beantwortet die Beispiel-Prompts lokal, App läuft auch ohne Modell |
| **v1.0.0 – Desktop-App fertig** | 15.01.2027 (Umsetzung ✅ 30.11., Release-Lauf grün; Praxistest offen) | Windows und Linux; Windows unsigniert (Signierung/Microsoft Store später, Entscheidung Lukas 30.11.2026); stabiles Projektformat, Benutzer-Doku (`docs/user/`), Release-Prozess erprobt (`docs/releasing.md`, Release Notes `docs/releases/v1.0.0.md`); macOS und iOS folgen mit v4.0.0 (on hold) | Installer für Windows und Linux im Release-Lauf getestet, keine offenen `bug`-Issues mit Priorität hoch |
| **v1.1.0 – Android-App fertig** | 05.02.2027 (Umsetzung ✅ 30.11. mit Issues #175–#177: Mobile-Layout, Android-Dateidialog, Hintergrunddienst, lokale KI auf dem Gerät, AAB/APK im Release-Lauf, Store-Texte in `docs/store/android/`; offen: Play-Konto, Upload-Schlüssel, 12 Tester durch Lukas) | Phase 7 Android: Mobile-UI (Modus 1, Ergebnisse, Assistent), Hintergrund-Rechnung, AAB-Build in CI, Play-Console-Eintrag | Signiertes AAB im geschlossenen Play-Store-Test |
| *Android öffentlich im Play Store* | ca. 19.02.2027 | 14 Tage geschlossener Test mit mindestens 12 Testern (Pflicht für private Entwicklerkonten), danach Review | App im Play Store sichtbar |
| **v1.2.0 – 2D-Feld ausgebaut** | 05.03.2027 (Umsetzung ✅ 01.12. mit Issues #180–#187: F5 mit Kopplung an den Transient-Solver, F6 mit σ(T)-Kopplung, Geometrie-Editor, Gmsh-Import; Release Notes `docs/releases/v1.2.0.md`) | F5 transiente Feld-Netzwerk-Kopplung, F6 2D-Wärmeleitung, freie Geometrie-Eingabe (einfach), Gmsh-Import optional | Neue Referenzfälle F5/F6 aktiv |
| **Windows-Signierung und Microsoft Store** | on hold, startet nur Lukas manuell (Entscheidung 01.12.2026; vorbereitet: #209, `docs/roadmap/on-hold.md`) | Windows-Pakete signieren (Code-Signing-Zertifikat oder Signierung durch den Store), MSIX-Paket, Eintrag im Microsoft Partner Center (Store-Texte, Datenschutz-URL, Altersfreigabe), Release-Lauf erzeugt das Store-Paket; Versionsnummer wird beim Start festgelegt | App im Microsoft Store veröffentlicht, Installer ohne SmartScreen-Warnung |
| **v2.0.0 – Ausbau** | 28.05.2027 (Umsetzung ✅ 01.12.2026 mit Issues #191–#202; Release Notes `docs/releases/v2.0.0.md`) | Phase 8: grafischer Schaltplan-Editor auf dem MNA-Netzlistenmodell (#196, #199), Magnetik-Designer mit Kern, Wicklung, Luftspalt, Steinmetz/iGSE, Dowell und R_ac/L aus dem 2D-Feld (#192), Lastprofile Modus 4 als thermische Langzeitsimulation mit Rainflow-Zählung (#191), Optimierer mit Mehrparameter-Sweeps, Pareto-Front und Vorschlägen des Assistenten (#193), Projektformat v8 (#197), Werkzeuge für Assistent/MCP/CLI/Python (#198), App-Seiten (#200); Follow-ups aus #189: Sättigung in F5 (#194), axialsymmetrisches F5/F6, transientes F6, σ(T) pro Region (#195) | Neue Referenzfälle (Modus 4 gegen RC-Sprungantwort, Magnetik gegen Dowell, Optimierer gegen geschlossene Lösungen, Sättigung gegen 1D-Magnetkreis) aktiv, Physik-Review bestanden |
| **v2.1.0 – Schaltplan im Projekt** | ✅ 01.12.2026 (Rückmeldung Lukas zum Schaltplan-Editor; Release Notes `docs/releases/v2.1.0.md`) | Projekttyp „Eigene Schaltung“ mit eingebettetem Schaltplan (Projektformat v9), neues Projekt aus dem Schaltplan-Editor oder aus Schaltplan-/SPICE-Datei, Editor direkt mit dem Projekt verknüpft, Zoom/Pan im Ergebnis-Plot per Touchpad und Knöpfen | Schaltungsprojekt anlegen, speichern, öffnen und berechnen; RC-Prüffall gegen geschlossene Lösung |
| **v2.2.0 – Bauteile und Thermik für eigene Schaltungen** | ✅ 01.12.2026 (Release Notes `docs/releases/v2.2.0.md`) | Bibliotheksbauteile an Schaltplansymbolen (Projektformat v10), elektrothermische Kopplung mit Sperrschichttemperaturen (Fixpunkt über die Schaltungssimulation), Parameter-Sweep und PDF-Bericht für eigene Schaltungen; Schaltplan-Editor mit Touch-Bedienung auf Android; vorbereitete On-hold-Meilensteine (`docs/roadmap/on-hold.md`, #208–#210) | MOSFET-, IGBT- und Dioden-Prüffälle gegen geschlossene Fixpunkt-Lösungen, Physik-Review bestanden |
| **v2.3.0 – Zweisprachigkeit und Wandlervorlagen** | 11.12.2026 (Umsetzung ✅ 02.12.2026, Release offen; Issues #224–#242, Plan in #225; Release Notes `docs/releases/v2.3.0.md`) | App zweisprachig Deutsch/Englisch (gen-l10n, Sprachwahl, alle Texte, KI-Antwortsprache; #224, #226–#230); neue Projektvorlagen Boost, DAB, Vollbrücke (isolierter Phase-Shift-Wandler), Flyback, Push-Pull, CLLC und bidirektionaler CLL (nach Hillers/Christen/Biela 2012) mit Modus 1 (wo geschlossene Formeln existieren, resonant als FHA-Näherung) und Modus 2/3; Transformator als Schaltungselement; für **jede** Vorlage (auch Buck, Halbbrücke, B6) ein hinterlegter Schaltplan; Projektformat v11 und Vorlagen-Register in Rust, aus dem die App ihre Formulare baut (#225, #231–#242); Schaltungslöser: steife Aus-Schleifen mit Rückwärts-Euler, Ereignisauflösung, Periodenneustart | Jede Vorlage lässt sich in beiden Sprachen anlegen, rechnen, speichern und laden; unabhängige Referenzfälle je Topologie aktiv, Physik-Review bestanden |
| **v2.4.0 – Kernel-Performance und Kreuzvalidierung** | 20.12.2026 (Umsetzung ✅ 07.12.2026, Release offen; Release Notes `docs/releases/v2.4.0.md`; Vorschlag 06.12.2026 aus dem Kreuzvergleich `benchmarks/xsim`; Arbeitsanweisung `docs/roadmap/v2.4.0-kernel-performance.md`, Issues #248–#254) | Dünnbesetzte LU für MNA und thermisches Netzwerk (K1), weniger Neufaktorisierungen im adaptiven Löser (K2), Löser-Statistik im Ergebnis (K3), Kreuzvergleich mit ngspice/OpenModelica/Julia-MTK um Diode, IGBT, Transformator und N = 10 000 erweitert (K4), Performance-Basislinie mit Rückschritt-Erkennung (K5), Genauigkeit bei engen Toleranzen untersucht (K6), Abtastgrenze von 10 000 Zeitpunkten aufgehoben (K7) | RC-Kette mit 2001 Elementen ≤ 0,5 s (vorher 12,65 s), 20 001 Elemente ≤ 10 s, kleine Fälle nicht langsamer, alle Referenz- und xsim-Fälle grün, Physik-Review bestanden |
| **v2.5.0 – Web-Demo** | ✅ 07.12.2026 (Start durch Lukas 07.12.; Release Notes `docs/releases/v2.5.0.md`, Doku `docs/web-demo.md`, #208) | `jouleon-ffi` als threaded WebAssembly (ohne llama.cpp und MCP-Server), Flutter Web (dart2wasm) mit Projektseite, Ergebnissen, Sweep, PDF-Bericht als Download, Projekt öffnen/speichern per Upload/Download; Veröffentlichung auf GitHub Pages aus dem Release-Lauf (Branch `gh-pages`); aus v2.0.0 abgetrennt (01.12.2026), Versionsnummer viermal verschoben | Demo läuft im Browser: Beispielprojekte im Web = nativ auf 4 signifikante Stellen, 20-Punkte-Sweep < 5 s, PDF als Download, keine Anfrage an fremde Server (automatischer Browser-Test in CI, Chromium und Firefox) |
| **v2.6.0 – Plot für Simulationsergebnisse** | ✅ 07.12.2026 (Wunsch von Lukas 07.12.; Release Notes `docs/releases/v2.6.0.md`, PR #271) | Plot-Reiter zeigt die Kurven von Projekt, Schaltplan-Editor und 2D-Feld-Transient; berechnete Signale aus Ausdrücken (z. B. `V(out) - V(out_n)`, `V(out) / I(V_1)`, `I(V_1) * 10`) im Rust-Kern mit abgeleiteter Einheit; ein Diagramm je Einheit mit gemeinsamem Zoom; Cursor A/B mit Δ, Δ/Δt, Mittelwert, Effektivwert, Min, Max; Notizen; Export CSV und PNG | Ausdrücke gegen Handwerte und geschlossene Formen (Sinus: Mittelwert, Effektivwert, Ableitung, Integral); ⟨I(L)⟩ = I_out im eingeschwungenen Buck; CSV enthält alle Abtastwerte |
| **v2.7.0 – Warnungen und Absicherung** | umgesetzt 07.12.2026 (geplant 18.12.2026, aus der Lückenliste Desktop/Android; Release Notes [v2.7.0](releases/v2.7.0.md)) | T_j,max je Bauteil mit Warnung (#215), B_sat in der Materialbibliothek und Sättigungswarnung (#275), Grenzen und Warnungen des Magnetik-Designs (#276), Größenlimit für Projektdateien (#222), Token für den MCP-Server (#214), Modell-Hash prüfen (#221) | Jede Warnung durch einen Referenzfall knapp unter und über der Grenze ausgelöst; zu große oder fremde Dateien und Anfragen ohne Token werden abgewiesen |
| **v2.8.0 – Android-Gleichstand** | umgesetzt 07.12.2026 (geplant 15.01.2027; Release Notes [v2.8.0](releases/v2.8.0.md)) | Magnetik-Designer, Lastprofile, Optimierer und Buck-Rechner im Handy-Layout (#277), lange Rechnungen ohne 3-Minuten-Grenze (#223), Grenzen des 2D-Feld-Transients nach Gerät (#278); der MCP-Server bleibt Desktop-only | Alle Seiten auf dem Handy erreichbar und bedienbar, 10-Minuten-Rechnung im Hintergrund läuft durch (Gerätetest Lukas) |
| **v2.9.0 – 2D-Feld in der App vollständig** | umgesetzt 08.12.2026 (geplant 05.02.2027; Release Notes [v2.9.0](releases/v2.9.0.md)) | Geometrie-Editor mit F5-Transient, F6-Thermik, Leitern aus mehreren Formen und Rand-Editor (#279), B-H-Kurve und axialsymmetrisches F5/F6 (#280), Gmsh-Materialzuordnung, Wärmestromdichte als Feldbild, DXF-Import (#281) | Eigene Geometrie = Vorlage auf 1e-6, Ringkern und Sättigung gegen geschlossene Formen, Physik-Review bestanden |
| **v2.10.0 – Magnetik und Lebensdauer** | umgesetzt 08.12.2026 (geplant 26.02.2027; Release Notes [v2.10.0](releases/v2.10.0.md)) | Transformatoren mit mehreren Wicklungen (#282), μ_r-Abfall, Steinmetz(T), DC-Vormagnetisierung (#283), Buck-Drossel in Modus 4 und Lebensdauermodelle LESIT/Bayerer (#284) | Referenzfälle gegen Dowell, Streuinduktivität, Datenblattkurven und Bayerer von Hand, Physik-Review bestanden |
| **v2.11.0 – Schaltplan und Wandlermodelle** | umgesetzt 08.12.2026 (geplant 12.03.2027; Release Notes [v2.11.0](releases/v2.11.0.md)) | Netz-Hervorhebung, mitgehende Drähte, SPICE-Import IGBT/STEP (#285), Sweep und Optimierer vereinheitlicht (#286), Modellgrenzen Flyback-CCM und Resonanzwandler (#246) | Flyback-Leistungsbilanz < 0,1 %, Resonanz-Schaltstrom gegen exakte Schaltung, Physik-Review bestanden |
| **v2.12.0 – Lokale KI Qualität** | umgesetzt 09.12.2026; Modell-Evaluation: 6/8 nach Mehrheit über 3 Seeds, Ziel 7/8 verfehlt, Folgeaufgabe offen (Wertprüfungen, `tj-step`, `busbar-rl`, v2-Prompts; [model-eval.md](assistant/model-eval.md)) (geplant 26.03.2027; Release Notes [v2.12.0](releases/v2.12.0.md)) | Lokales 7B-Modell auf 7/8 Prüf-Prompts, strukturierte Warnungen (#173), Compact-Werkzeugsatz um die 2.0-Werkzeuge (#287) | `jouleon assistant --eval` mit 7/8 über mehrere Läufe stabil |
| **v2.13.0 – Parallele Sweeps und Surrogatmodelle** | umgesetzt 10.12.2026, gestartet von Lukas (#305; Release Notes [v2.13.0](releases/v2.13.0.md), Methode [surrogate.md](surrogate.md)); Patch [v2.13.1](releases/v2.13.1.md) 11.12.2026: Reiter in den Einstellungen wählbar (Standard Projekt, Schaltplan, Plot), Windows-Release-Lauf repariert; Patch [v2.13.2](releases/v2.13.2.md): Assistent nur bei eingerichteter KI | Sweep-Punkte parallel in `jouleon-io` (bitgleich zu seriell); Surrogat-gestützte Optimierung bis 6 Parameter mit RBF (Standard) oder Burn-MLP-Ensemble, Kernel prüft jeden Kandidaten nach; KI-Werkzeug `optimize_design`, MCP, CLI `--surrogate`, Optimierer-Seite der App; MSRV 1.95 | Optimum innerhalb 1 % des Kernel-Minimierers mit höchstens 10 % der Kernel-Läufe eines Gitters; nur Kernel-Werte in Ergebnis, Bericht und Export |
| **v2.14.0 – Feldsonde, Verstärker, Messkette und 3D-Ansicht** | ✅ umgesetzt 10.–12.12.2026 (Vorschlag #308, Pakete A1–A5; Release Notes [v2.14.0](releases/v2.14.0.md)); Tag legt Lukas an | Feldsonde in `jouleon-fem2d`, gesteuerte Quellen und idealer Operationsverstärker, Kondensator-Maschen im Transient-Löser (#303), axialsymmetrische Elektrostatik, Messketten-Blöcke (Sensor, Sinc-Wandler), 3D-Ansicht der 2D-Feldergebnisse, Rechenzeit aus dem Rust-Kern | Referenzfälle gegen geschlossene Formen, Physik-Review bestanden |
| **v3.0.0 – Aufteilung in mehrere Repositories** | 29.01.2027 (Plan 12.12.2026, Wunsch von Lukas; startet nur Lukas; Issues #319–#325; Plan [multi-repo-strategie.md](roadmap/multi-repo-strategie.md)) | Jouleon in der GitHub-Organisation Rievadt: Bausteine `jouleon-core`, `jouleon-fem2d`, `jouleon-library`, `jouleon-io` (+ surrogate), `jouleon-ai` (+ llm), `jouleon-mcp`, `jouleon-python`, `jouleon-app` (Flutter + `jouleon-ffi`) als eigene Repositories und Cargo-Pakete mit eigener SemVer-Version (erst privat über Git-Tags, crates.io nach den Lizenzaufgaben); Dach-Repo `jouleon` (heutiges Repo, übertragen) mit CLI, Pins, Referenzfällen, Roadmap und Release-Pipeline; Repo `jouleon-ci` mit gemeinsamen Workflows; GitHub Project „Jouleon Roadmap“ über alle Repos; Go/No-go durch Lukas nach den unteren Bausteinen | Release v3.0.0 aus dem Verbund mit Kompatibilitätstabelle, alle Referenzfälle auf den gepinnten Versionen grün, Release-Pakete wie v2.14.x |
| **v4.0.0 – Apple-Apps fertig (macOS + iOS)** | on hold, startet nur Lukas manuell (Entscheidung 01.12.2026; vorbereitet: #210, `docs/roadmap/on-hold.md`) | macOS- und iOS-Unterstützung erst nach der fertigen Desktop-App (Entscheidung Lukas, 30.11.2026): macOS-Build (universal, signiert, notarisiert, DMG) und CI-Jobs wieder einschalten, llama.cpp-Link auf Apple (OpenSSL in cpp-httplib, Metal); Phase 7 iOS: XCFramework, TestFlight, App-Store-Review (Modelle als Download) | Signiertes DMG und App in TestFlight bzw. im App Store |

## Annahmen der Schätzung

**Entwicklung:** Agenten-Wellen mit dem Claude-Max-Abo, Lukas reviewt, testet und entscheidet.

- **Bisheriges Tempo:** Phasen 0–4 und der FEM-Kern entstanden in drei Tagen
  (27.–29.11.2026, PRs #2–#131). Das war reine Kern- und App-Logik, die sich mit Referenzfällen
  automatisch prüfen lässt.
- **Nutzungslimits:** Die Wellen liefen fast täglich in Limits (5-Stunden-Fenster, Wochen- und
  Monatslimit; z. B. Abbruch am 29.11. bis zum Reset). Gerechnet wird darum mit etwa **4–5
  produktiven Agenten-Tagen pro Woche** und **2–3 Tagen pro kleinerer Phase** statt einer Phase
  pro Tag.
- **CI-Budget:** wenige, größere PRs; Windows-Jobs nur auf `main` oder mit Label `ci:full`.
  macOS- und iOS-Jobs sind bis v4.0.0 abgeschaltet. Ein Release-Lauf (alle Plattformen und
  Wheels) kostet deutlich mehr als ein PR.
- **Menschliche Engpässe** bestimmen ab der Beta den Takt, nicht die Agenten:
  - Praxistest und Rückmeldungen von Lukas (Beta, KI-Qualität).
  - **Signierung:** v1.0 bleibt unsigniert (Entscheidung Lukas, 30.11.2026); Windows-Signierung
    und Microsoft Store sind ein eigener Meilenstein (on hold, Start durch Lukas). Apple Developer
    Program (99 USD/Jahr) erst für v4.0.0 (on hold).
  - **Play Store:** Google-Play-Konto (25 USD einmalig) und 12 Tester für 14 Tage.
  - **App Store:** Review-Dauer ist nicht planbar (meist 1–3 Tage, Ablehnungen möglich).
  - **Echte Geräte:** Leistung auf Android/iOS und 60 fps im Plot lassen sich nur auf echter
    Hardware prüfen.
- **Feiertage** 24.12.2026–06.01.2027 mit wenig Kapazität eingeplant.
- **Puffer:** Jeder Termin ab v0.3.0 enthält etwa 30 % Puffer. Bei Verzug verschieben sich die
  folgenden Meilensteine, die Reihenfolge bleibt.

## Abhängigkeiten

- Android, macOS und iOS bauen auf der Desktop-App 1.0 (Windows, Linux) auf (gleicher
  Flutter-Code, eigene Mobile-UI). Der Rust-Kern läuft im CI-Build-Check für
  `aarch64-linux-android`; der iOS-Check ist wie alle Apple-Jobs bis v4.0.0 abgeschaltet.
- Die lokale KI (v0.4.0) ist für Desktop 1.0 eingeplant; auf Mobile kommt sie mit kleinen
  Modellen als Download.
- Der 2D-Feld-Ausbau (v1.2.0) hängt nur vom Kern ab; er läuft parallel zum geschlossenen
  Play-Store-Test von v1.1.0.
- Die Aufteilung in mehrere Repositories (v3.0.0) braucht vor R2 die vorbereitete Organisation Rievadt (Lukas, #320)
  und für crates.io die Lizenzaufgaben #256–#261. Während R3–R5 sollten keine großen
  Feature-Wellen parallel laufen, weil Ordner umziehen.

## Pflege

- Neue Issues bekommen beim Anlegen den passenden Meilenstein (im Issue-Formular rechts oder in
  `milestones.json` unter `issues`).
- Nach jedem Meilenstein: Release taggen (`vX.Y.Z` bzw. `vX.Y.Z-beta`), Release Notes unter
  `docs/releases/<tag>.md`, Termine in diesem Dokument nachziehen.
- Mit v3.0.0 kommt das GitHub Project „Jouleon Roadmap“ in Rievadt (alle Jouleon-Repos).
  Bis dahin ist ein GitHub Project mit Roadmap-Ansicht optional: in GitHub *Projects → New project →
  Roadmap*, Issues des Repos hinzufügen, Gruppierung nach *Milestone*. Die Zeitachse übernimmt
  dann die Fälligkeitsdaten der Milestones.
