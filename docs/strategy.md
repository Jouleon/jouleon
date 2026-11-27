# Jouleon – Implementierungsstrategie

Stand: 27.11.2026 · Status: Entwurf zur Diskussion (überarbeitet: Desktop-Priorität, Flutter-Erfahrung)

Dieses Dokument beschreibt, wie Jouleon technisch umgesetzt werden kann: Programmiersprache,
Architektur, Rechenkern, KI-Funktionen, MCP-Schnittstelle und eine Roadmap in Phasen.

## 1. Anforderungen

| # | Anforderung | Konsequenz für die Technik |
|---|-------------|----------------------------|
| A1 | Läuft auf Windows, Linux, macOS, Android und iOS | Ein gemeinsamer Kern, der für alle fünf Plattformen kompiliert; UI-Framework mit Mobile-Support |
| A2 | Möglichst alles lokal / offline | Solver, Bauteil-Bibliothek, Projektdaten und KI-Modell laufen auf dem Gerät; Cloud nur optional |
| A3 | Berechnung von Verlustleistung, elektrisch und thermisch gekoppelt | Eigener numerischer Kern (Netzwerk-Solver, Verlustmodelle, thermische Netzwerke) |
| A4 | KI-Funktionen | Lokales LLM (on-device) plus optional Cloud-Modell; der Assistent nutzt dieselben Werkzeuge wie MCP |
| A5 | MCP-Schnittstelle | Jouleon ist MCP-Server (Simulationen starten, Ergebnisse lesen); optional auch MCP-Client |
| A6 | Wartbar durch ein kleines Team | Möglichst wenige Sprachen, eine Codebasis für alle Plattformen |
| A7 | **Desktop hat Priorität**, Mobile folgt | Desktop-Bedienung (Maus, große Plots, mehrere Fenster) zuerst optimieren; Mobile darf später kommen |
| A8 | Vorhandene Erfahrung mit Flutter/Dart | Einarbeitungszeit beim UI-Framework sparen |

## 2. Empfehlung in Kürze

> **Rechenkern in Rust, Oberfläche mit Flutter (Dart), verbunden über
> `flutter_rust_bridge`, lokale KI über llama.cpp, MCP-Server mit dem offiziellen
> Rust-SDK (`rmcp`).** Tauri 2 ist eine gleichwertige Alternative (Abschnitt 3.2).

Begründung: Rust kompiliert ohne Laufzeitumgebung nativ auf alle fünf Plattformen (und
zusätzlich nach WebAssembly), ist so schnell wie C++, aber speichersicher. Flutter ist auf
Windows, Linux, macOS, Android und iOS stabil, und mit vorhandener Flutter-Erfahrung ist die
Oberfläche am schnellsten gebaut. Weil die gesamte Physik im Rust-Kern liegt, bleibt die
UI-Entscheidung austauschbar.

## 3. Vergleich der Optionen

### 3.1 Sprache für den Rechenkern

| Option | Stärken | Schwächen | Bewertung |
|--------|---------|-----------|-----------|
| **Rust** | Native Performance, speichersicher, ein Build-System (Cargo) für alle Ziele inkl. Android/iOS/WASM, gute Numerik-Crates (`faer`, `nalgebra`), Python-Bindings über PyO3 | Steilere Lernkurve, weniger fertige Simulations-Bibliotheken als C++ | **Empfohlen** |
| C++ (20/23) | Größtes Ökosystem für Numerik (Eigen, SUNDIALS, KLU), bekannte Sprache in der Branche | Speicherfehler, Cross-Compiling für Mobile mühsam (CMake, NDK, Xcode), langsamere Entwicklung | Gute Alternative, wenn das Team C++ bereits beherrscht |
| Python (NumPy/SciPy) | Sehr schnell für Prototypen, ideal für Validierung | Auf Android/iOS kaum produktiv nutzbar, langsam bei eigenen Schleifen, schwer zu verteilen | Nur für Prototypen, Validierung und Scripting über Bindings |
| Kotlin Multiplatform | Gute Mobile-Integration, eine Sprache für Kern + UI | Numerik-Ökosystem schwach, Native-Performance auf iOS/Desktop schwächer, kaum WASM | Nicht empfohlen für den Kern |
| Julia | Hervorragend für Differentialgleichungen (DifferentialEquations.jl) | Keine Mobile-Unterstützung, große Laufzeit | Nicht geeignet für A1 |

### 3.2 Framework für die Oberfläche

| Option | Stärken | Schwächen | Bewertung |
|--------|---------|-----------|-----------|
| **Flutter (Dart) + `flutter_rust_bridge`** | Stabil auf allen 5 Plattformen, sehr ausgereift auf Android/iOS, einheitliches Rendering (sieht überall gleich aus), gute Performance auch bei großen Plots (eigenes Rendering mit Impeller/Skia), **vorhandene Erfahrung** | Zweite Sprache (Dart) neben Rust; weniger fertige Bibliotheken für technische Plots und Schaltplan-Editoren, diese werden teilweise selbst gezeichnet (`CustomPainter`); größere App-Pakete | **Empfohlen** |
| **Tauri 2 + TypeScript/Svelte** | Rust-Kern direkt eingebunden (keine Brücke), kleine Pakete (System-WebView), riesige Auswahl an Web-Bibliotheken für Plots und Schaltplan-Editoren, gleiche UI auch als Web-Demo | Dritte Sprache (TypeScript), Mobile-Unterstützung erst seit Tauri 2.0 (Okt. 2024) und weniger ausgereift, WebView-Unterschiede zwischen Plattformen (WebView2, WebKitGTK, WKWebView) | **Gleichwertige Alternative** |
| Qt 6 (C++/QML) | Sehr ausgereift für technische Desktop-Software, gute Diagramme | Lizenzfragen (LGPL/kommerziell), Mobile-Builds aufwendig, zwingt zu C++ | Nur bei C++-Kern sinnvoll |
| Compose Multiplatform | Native Mobile-UI, Kotlin | iOS/Desktop noch weniger ausgereift, Brücke zu Rust nötig | Nicht empfohlen |
| egui / Slint (reines Rust) | Eine Sprache, sehr schnell | Weniger Komponenten, Mobile eingeschränkt, Bedienung weniger „nativ“ | Eventuell für interne Werkzeuge |

#### Flutter und Tauri im direkten Vergleich

| Kriterium | Flutter + Rust | Tauri 2 + Rust |
|-----------|----------------|----------------|
| Desktop (Windows/Linux/macOS) | stabil | stabil, sehr ausgereift |
| Android / iOS | sehr ausgereift, große Plugin-Auswahl | funktioniert seit 2.0, kleineres Plugin-Angebot, mehr Handarbeit bei nativen Funktionen |
| Anbindung des Rust-Kerns | über `flutter_rust_bridge` (generierter Code, async, Streams) – bewährt, aber eine Schicht mehr | direkt über Tauri-Commands, gleicher Prozess |
| Sprachen im Projekt | Rust + Dart | Rust + TypeScript |
| Plots / Schaltplan-Editor | Bibliotheken vorhanden (z. B. `fl_chart`, `graphic`), für Messdaten-Plots mit vielen Punkten und den Editor eher eigene Widgets | sehr große Auswahl (uPlot, ECharts, Plotly; Editor-Bausteine wie JointJS/React Flow) |
| Paketgröße | ca. 20–40 MB | ca. 5–15 MB |
| Web-Demo | Flutter Web möglich, Kern als WASM | natürlich, Kern als WASM |
| Vorhandene Erfahrung | **ja** | nein |

**Antwort auf die Frage „geht Tauri mit mobiler Anwendung?“:** Ja. Seit Tauri 2.0 werden
Android und iOS offiziell unterstützt; der Desktop-Teil ist reifer als der Mobile-Teil.
Für eine Desktop-zuerst-Strategie wäre Tauri also ausreichend. Den Ausschlag für Flutter
gibt die vorhandene Erfahrung: Sie spart Einarbeitung und senkt das Risiko auf Mobile.

**Entscheidungspunkt:** In Phase 0 einen kleinen Prototyp bauen (Rust-Kern + Plot mit
100 000 Punkten + Parameter-Formular) – mit Flutter als Hauptweg. Der Kern ist von der UI
unabhängig, ein späterer Wechsel betrifft nur die Oberfläche.

## 4. Architektur

```
┌────────────────────────────────────────────────────────────────────┐
│  Oberfläche (Flutter/Dart; Alternative: Tauri 2 + TypeScript)       │
│  Schaltplan-Editor · Parameter · Plots · Wärmekarte · KI-Chat       │
└───────────────▲────────────────────────────────────────────────────┘
                │ flutter_rust_bridge (generierte, typisierte Dart-API; async/Streams)
┌───────────────┴────────────────────────────────────────────────────┐
│  jouleon-app (Rust): Projektverwaltung, Jobs, Undo/Redo, Settings   │
├──────────────┬──────────────────┬─────────────────┬────────────────┤
│ jouleon-core │ jouleon-library  │ jouleon-ai      │ jouleon-mcp    │
│ Solver,      │ Bauteil-DB       │ lokales LLM,    │ MCP-Server     │
│ Verlust- und │ (SQLite),        │ Agent-Schleife, │ (stdio + HTTP) │
│ Thermomodelle│ Datenblatt-Import│ Cloud optional  │                │
└──────────────┴──────────────────┴─────────────────┴────────────────┘
         ▲                                     ▲
         │ PyO3                                │ gleiche Werkzeug-Definitionen
   jouleon-py (Python-Paket)          externe Agenten (Claude, IDEs, …)
```

Grundregel: **Der Kern kennt keine UI.** Alles, was die UI kann, ist auch über die
Rust-API, über Python und über MCP erreichbar. Die Flutter-App enthält keine Physik,
nur Darstellung und Bedienung. Damit sind KI-Assistent, MCP und
Automatisierung keine Zusatzfunktionen, sondern andere Zugänge zum selben Kern.

### 4.1 Cargo-Workspace

| Crate | Inhalt |
|-------|--------|
| `jouleon-core` | Datenmodell (Netzliste, Bauteile, Thermo-Netz), Solver, Verlustmodelle; keine I/O, `no_std`-nah, kompiliert auch nach WASM |
| `jouleon-library` | Bauteil-Bibliothek in SQLite, Import von Datenblattwerten, Foster/Cauer-Modelle, Kennlinien |
| `jouleon-io` | Projektformat (`.jouleon`, JSON/ZIP), Export (CSV, HDF5 optional), Import von SPICE-Netzlisten (Teilmenge) |
| `jouleon-ai` | Abstraktion über LLM-Anbieter (lokal via llama.cpp, optional Cloud), Werkzeugaufrufe |
| `jouleon-mcp` | MCP-Server auf Basis von `rmcp` |
| `jouleon-cli` | Kommandozeile für Batch-Läufe und CI-Tests |
| `jouleon-py` | Python-Bindings (PyO3/maturin) |
| `jouleon-ffi` | Schmale API-Schicht für `flutter_rust_bridge` (nur Datentypen + Aufrufe, keine Logik) |
| `app/` | Flutter-Anwendung (Dart) |

## 5. Rechenkern: elektrische und thermische Simulation

### 5.1 Ein Solver für beide Domänen

Thermische Netzwerke sind elektrische Analoga: Verlustleistung entspricht Strom,
Temperatur entspricht Spannung, thermischer Widerstand und Wärmekapazität entsprechen R
und C. Jouleon nutzt deshalb **einen** Netzwerk-Solver auf Basis der
**modifizierten Knotenanalyse (MNA)** für beide Domänen:

- dünnbesetzte Matrizen, LU-Zerlegung mit `faer` (reines Rust, schnell, läuft überall),
- implizite Zeitintegration (Trapez / BDF2) mit Schrittweitensteuerung,
- Newton-Raphson für nichtlineare Bauteile.

### 5.2 Simulationsmodi (in dieser Reihenfolge umsetzen)

1. **Arbeitspunkt-Verlustrechnung (analytisch/gemittelt):** Ströme aus Topologie-Formeln
   (z. B. Tiefsetzsteller, Halbbrücke, B6-Wechselrichter mit Sinus-PWM) – sehr schnell,
   ideal für Mobile und für die KI.
2. **Schaltzyklus-Simulation mit idealen Schaltern:** stückweise lineare Simulation
   (ähnlich wie bei gängigen Systemsimulatoren der Leistungselektronik), Verluste aus
   Kennfeldern statt aus Halbleiter-Physik. Gutes Verhältnis aus Genauigkeit und Tempo.
3. **Periodischer eingeschwungener Zustand:** Shooting-Verfahren, damit nicht
   tausende Perioden simuliert werden müssen.
4. **Thermische Langzeitsimulation:** Lastprofile (z. B. Fahrzyklen) über Minuten bis
   Stunden, mit gemittelten Verlusten pro Periode.
5. Später: detaillierte Halbleitermodelle (SPICE-ähnlich) für einzelne Schaltvorgänge.

### 5.3 Verlustmodelle

| Bauteil | Modell |
|---------|--------|
| MOSFET / SiC / GaN | Leitverluste über R_DS(on)(T_j, I); Schaltverluste über E_on/E_off(I, U, T_j)-Kennfelder aus dem Datenblatt; Q_rr / E_rec der Body-Diode |
| IGBT + Diode | U_CE0 + r_CE·I (temperaturabhängig); E_on/E_off/E_rec-Kennfelder |
| Kondensatoren | ESR(f, T), Rippelstrom-Analyse |
| Induktivitäten / Trafos | Kernverluste nach Steinmetz / iGSE; Wicklungsverluste mit Skin- und Proximity-Effekt (Dowell) |
| Leiterbahnen / Stromschienen | I²R mit temperaturabhängigem Widerstand |

### 5.4 Elektrothermische Kopplung

Verluste hängen von der Sperrschichttemperatur ab, die Temperatur hängt von den Verlusten
ab. Jouleon koppelt beide Netzwerke in einer Fixpunkt-Iteration (für Modus 1–3) bzw. mit
Austausch pro Zeitschritt oder Periode (Modus 4). Thermische Modelle:

- Foster- und Cauer-Netzwerke aus Datenblättern (Z_th-Kurven), automatische
  Foster→Cauer-Umrechnung,
- Kühlkörper, Wärmeleitpaste, Gehäuse und Umgebung als eigene Bauteile,
- später: 2D/3D-Wärmeleitung mit FEM für Kühlkörper (optional, nur Desktop).

### 5.5 Validierung

- Referenzfälle mit analytischer Lösung (RC-Glieder, Tiefsetzsteller, Z_th-Sprungantwort),
- Vergleich mit Messdaten und etablierten Simulatoren,
- Python-Referenzimplementierung (NumPy/SciPy) für einzelne Modelle als Test-Orakel,
- alle Referenzfälle laufen in der CI über `jouleon-cli`.

## 6. KI-Funktionen

### 6.1 Was die KI tun soll

- **Schaltung aufbauen:** „Halbbrücke mit zwei SiC-MOSFETs, 800 V, 50 A, 20 kHz“ → Projekt.
- **Bauteile vorschlagen:** passende Halbleiter und Kühlkörper aus der Bibliothek.
- **Datenblatt-Import:** Werte und Kennlinien aus PDF-Datenblättern extrahieren
  (mit Kontrolle durch den Nutzer).
- **Ergebnisse erklären:** „Warum ist T_j bei 145 °C?“ → Aufschlüsselung der Verluste.
- **Optimieren:** Parameter-Sweeps vorschlagen und auswerten (Schaltfrequenz, R_G, Kühlung).

### 6.2 Lokal zuerst

| Ebene | Umsetzung |
|-------|-----------|
| Lokales Modell | llama.cpp über Rust-Bindings (`llama-cpp-2`), GGUF-Modelle mit 1–8 Mrd. Parametern; Metal (macOS/iOS), Vulkan/CUDA (Windows/Linux), CPU/Vulkan auf Android |
| Plattform-KI | Optional Nutzung von Apple Foundation Models (iOS/macOS) und Gemini Nano (Android), wenn verfügbar |
| Cloud (optional, Opt-in) | Anthropic Claude oder andere Anbieter per API-Schlüssel des Nutzers – für komplexe Aufgaben; Daten verlassen das Gerät nur nach Zustimmung |
| Ohne KI | Jouleon ist voll nutzbar ohne jedes Modell |

Kleine lokale Modelle sind bei Physik unzuverlässig. Deshalb gilt: **Die KI rechnet nie
selbst.** Sie ruft nur Werkzeuge des Kerns auf (z. B. `run_simulation`, `get_losses`) –
die Zahlen kommen immer aus dem Solver. Die Werkzeuge sind dieselben wie beim MCP-Server
(Abschnitt 7), es gibt also nur eine Werkzeug-Definition.

## 7. MCP-Schnittstelle

Jouleon stellt einen **MCP-Server** bereit (offizielles Rust-SDK `rmcp`):

| Transport | Einsatz |
|-----------|---------|
| stdio (`jouleon-cli mcp`) | Claude Desktop, Claude Code, IDEs auf demselben Rechner |
| Streamable HTTP auf `localhost` | Laufende Desktop-App; Agent sieht dasselbe Projekt wie der Nutzer |
| In-Process | Eingebauter KI-Assistent, auch auf Android/iOS (dort kein externer Server) |

Geplante Werkzeuge (Auszug):

| Werkzeug | Funktion |
|----------|----------|
| `list_components`, `get_component` | Bauteil-Bibliothek durchsuchen |
| `create_project`, `add_component`, `connect` | Schaltung und Thermo-Netz aufbauen |
| `set_operating_point` | Spannung, Strom, Frequenz, Modulation, Umgebungstemperatur |
| `run_simulation` | Simulation starten (Modus wählbar), liefert Job-ID |
| `get_losses`, `get_temperatures`, `get_waveform` | Ergebnisse abfragen |
| `sweep` | Parameterstudie |

Ressourcen: Projekte und Ergebnisse als MCP-Resources (`jouleon://project/…`).
Prompts: Vorlagen wie „Verlustbilanz erstellen“ oder „Kühlkörper dimensionieren“.

Optional später: Jouleon als **MCP-Client**, um externe Server (z. B. Hersteller-Datenbanken)
einzubinden.

## 8. Daten und Formate

- **Projektdatei** `.jouleon`: ZIP mit JSON (Schaltung, Parameter) und binären Ergebnissen;
  versioniert und mit Migrationspfad.
- **Bauteil-Bibliothek:** SQLite, lokal; Bibliotheks-Updates als signierte Pakete, offline
  importierbar.
- **Import:** SPICE-Netzlisten (Teilmenge), CSV-Kennlinien, Z_th-Daten; Schnittstellen zu
  gängigen thermischen Beschreibungsformaten als spätere Erweiterung.
- **Export:** CSV, PNG/SVG-Plots, PDF-Bericht, optional HDF5.

## 9. Plattform-spezifische Punkte

| Plattform | Hinweis |
|-----------|---------|
| Windows / Linux / macOS | **Erste Zielplattform**, volle Funktion; Verteilung über MSI/MSIX, AppImage/Flatpak, DMG (signiert, notarisiert) |
| Android | Flutter-Build, Rust-Kern als `.so` (cargo-ndk); große Simulationen im Hintergrund-Service; Modelle zum Nachladen |
| iOS | Flutter-Build, Rust-Kern als statische Bibliothek/XCFramework; App-Store-Regeln: Modelle als On-Demand-Download, keine Code-Nachladung |
| Web (optional) | `jouleon-core` als WASM, UI über Flutter Web, für eine Demo im Browser |

Auf Mobilgeräten steht der Schwerpunkt auf Modus 1 (schnelle Verlustrechnung), Ergebnis-Ansicht
und KI-Assistent. Lange Simulationen sind möglich, aber nicht der Hauptanwendungsfall.

## 10. Roadmap

| Phase | Ziel | Inhalt | Dauer (grob) |
|-------|------|--------|--------------|
| **0 – Fundament** | Technik bestätigen | Cargo-Workspace, Flutter-App mit `flutter_rust_bridge`, CI baut Windows/Linux/macOS (Android/iOS nur Build-Check), Prototyp mit großem Plot, Lizenz der Abhängigkeiten prüfen | 3–4 Wochen |
| **1 – Verlustrechner (MVP)** | Erster Nutzen | Modus 1 für Tiefsetzsteller, Halbbrücke, B6-Wechselrichter; Halbleiter-Verlustmodelle; Foster-Netzwerk; T_j-Kopplung; kleine Bauteil-Bibliothek; CLI | 2–3 Monate |
| **2 – Desktop-App** | Bedienbar | Projektformat, Parameter-Editor, Plots, Verlustbilanz, PDF-Export, Installer | 2 Monate |
| **3 – MCP + Python** | Automatisierbar | MCP-Server (stdio + HTTP), Python-Paket, Beispiele mit Claude | 1 Monat |
| **4 – Transient-Solver** | Genauer | MNA-Solver, Schaltzyklus-Simulation (Modus 2), Shooting (Modus 3), Validierung | 3–4 Monate |
| **5 – Lokale KI** | Assistent | llama.cpp-Integration, Werkzeug-Aufrufe, Datenblatt-Import, Cloud-Opt-in | 2 Monate |
| **6 – Mobile-Release** | Überall | Mobile-UI, Android- und iOS-Store-Release, Modell-Download | 2 Monate |
| **7 – Ausbau** | Breite | Schaltplan-Editor, Magnetik, Lastprofile (Modus 4), FEM-Kühlkörper, Optimierer | laufend |

Phasen 3 und 5 können vorgezogen werden, wenn KI und MCP früh sichtbar sein sollen – der
Kern muss dafür nur Modus 1 können.

## 11. Risiken

| Risiko | Gegenmaßnahme |
|--------|---------------|
| Solver-Genauigkeit und Konvergenz | Früh mit Referenzfällen und Messdaten testen; mit stückweise linearen Modellen starten |
| Datenblatt-Daten fehlen oder sind ungenau | Klare Datenmodelle mit Herkunftsangabe; Interpolation dokumentieren; KI-Import nur mit Bestätigung |
| Brücke Rust ↔ Dart (Build-Komplexität, Versionen) | `jouleon-ffi` schmal halten, Brücken-Code generieren, in CI auf allen Plattformen bauen; Tauri als Plan B (Kern bleibt unverändert) |
| Technische Plots in Flutter (viele Datenpunkte) | Früh im Prototyp messen; Daten im Rust-Kern ausdünnen (Min/Max-Decimation) vor der Übergabe |
| Lokale LLMs zu groß / zu langsam auf Mobile | Kleine Modelle, Plattform-KI nutzen, Cloud als Opt-in; App funktioniert ohne KI |
| App-Store-Regeln (iOS) | Modelle als Daten-Download, keine ausführbaren Plugins nachladen |
| Aufwand für ein kleines Team | Strikter MVP-Fokus (Phase 1), eine Sprache im Kern, CI-Automatisierung |

## 12. Offene Fragen an Lukas

1. Welche Topologien und Bauteile sind für den ersten Anwendungsfall am wichtigsten
   (z. B. Traktionsumrichter mit SiC, DC/DC-Wandler, Ladegeräte)?
2. Soll Jouleon Open Source (MIT) bleiben, auch für die Bauteil-Bibliothek?
3. Gibt es Messdaten oder Referenzsimulationen für die Validierung?
4. ~~Hat Mobile oder Desktop zuerst Priorität?~~ Beantwortet: Desktop zuerst, Flutter-Erfahrung vorhanden.
5. Ist ein Cloud-KI-Anbieter als Opt-in erwünscht, oder soll es strikt nur lokal sein?
