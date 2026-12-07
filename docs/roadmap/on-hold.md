# Vorbereitete Meilensteine (on hold)

Diese drei Meilensteine sind vorbereitet, aber **nicht gestartet**. Jeder startet nur, wenn
Lukas ihn ausdrücklich anstößt (Entscheidung 01.12.2026). Die Abschnitte halten fest, was
schon da ist, was zu tun ist und woran die Arbeit gemessen wird, damit ein späterer Thread ohne
Rückfragen loslegen kann. Je Meilenstein gibt es ein GitHub-Issue mit derselben Checkliste.

| Meilenstein | Issue | Voraussetzung von Lukas |
|---|---|---|
| v2.5.0 – Web-Demo (optional) | #208 | ✅ umgesetzt 07.12.2026 (Start durch Lukas), siehe `docs/web-demo.md`; offen für Lukas: GitHub Pages einschalten |
| Windows-Signierung und Microsoft Store | #209 | Partner-Center-Konto; Entscheidung Store-Signierung oder eigenes Zertifikat |
| v3.0.0 – Apple-Apps (macOS + iOS) | #210 | Apple Developer Program (99 USD/Jahr), ein Mac für Tests |

---

## v2.5.0 – Web-Demo (optional)

> **Umgesetzt am 07.12.2026** (Lukas hat den Meilenstein gestartet). Stand, Aufbau, Build und Test:
> [`docs/web-demo.md`](../web-demo.md). Der Abschnitt bleibt als Auftrag stehen; die Haken unten
> sind erfüllt. Hosting: GitHub Pages (Branch `gh-pages` aus dem Release-Lauf); Lukas schaltet
> Pages einmalig in den Repository-Einstellungen ein.

**Ziel.** Eine Demo im Browser, ohne Installation: Modus 1 (Verlustbilanz eines Buck-,
Halbbrücken- oder B6-Projekts) mit Ergebnissen und Sweep, alles lokal im Browser gerechnet.

**Ausgangslage.**
- `jouleon-core` und `jouleon-library` bauen für `wasm32-unknown-unknown` (CI-Job „WASM build
  check“ prüft das bei jedem PR).
- `flutter_rust_bridge` 2.13 erzeugt bereits `frb_generated.web.dart`; `jouleon-ffi` selbst ist
  noch nicht für WASM gebaut (es zieht `jouleon-io`, `jouleon-fem2d`, `jouleon-ai` und die
  lokale KI mit llama.cpp).
- Die App hat Dateidialoge, Hintergrunddienst und lokale KI über Plattform-Code; im Web fehlen
  sie.

**Arbeitspakete.**
1. `jouleon-ffi` mit Feature-Schalter `web`: ohne llama.cpp, ohne Threads/Dateisystem;
   `cargo check --target wasm32-unknown-unknown -p jouleon-ffi --no-default-features
   --features web` in CI.
2. Flutter-Web-Build (`flutter build web --wasm`), Einstieg nur mit Projekt-Seite (Modus 1),
   Ergebnissen, Sweep und PDF-Bericht (Download statt Speichern-Dialog). Schaltplan, 2D-Feld,
   Assistent und Datei-Öffnen ausgeblendet oder als „nur in der Desktop-App“ markiert.
3. Projekt laden/speichern über Browser-Download/-Upload (`.jouleon`).
4. Veröffentlichung als statische Seite (GitHub Pages) aus dem Release-Lauf; kein Server, keine
   Daten verlassen den Browser.
5. Hinweis in `docs/user/README.md` und auf der Seite: Demo, Rechenkern identisch mit der App.

**Abnahmekriterien.**
- [x] Die Demo lädt in aktuellem Chrome, Firefox und Edge (Desktop) und rechnet das
      Beispielprojekt `examples/projects/buck.jouleon` mit denselben Zahlen wie die Desktop-App
      (gleiche Verlustbilanz auf 4 signifikante Stellen, automatischer Test).
- [x] Sweep über f_sw mit 20 Punkten läuft ohne Einfrieren der Seite (< 5 s auf einem
      Mittelklasse-Laptop).
- [x] PDF-Bericht wird als Download erzeugt.
- [x] Kein Netzwerkzugriff nach dem Laden (geprüft mit den Entwicklerwerkzeugen).
- [x] CI baut die Web-Version bei jedem PR (Linux), der Release-Lauf veröffentlicht sie.

---

## Windows-Signierung und Microsoft Store

**Ziel.** Windows-Pakete ohne SmartScreen-Warnung und die App im Microsoft Store.

**Ausgangslage.**
- `release.yml` kann bereits signieren: Azure Artifact Signing (bevorzugt) oder ein
  PFX-Zertifikat; ohne Secrets bleiben die Pakete unsigniert (heutiger Stand, Entscheidung
  30.11.2026). Einrichtung in [`docs/releasing.md`](../releasing.md).
- MSI und ZIP werden gebaut; ein MSIX-Paket fehlt.
- Store-Texte gibt es nur für Android (`docs/store/android/`).

**Arbeitspakete.**
1. Entscheidung (Lukas): Store-Signierung (der Store signiert MSIX selbst, kostenlos für
   Einzelentwickler) oder eigenes Zertifikat/Azure Artifact Signing für MSI/ZIP außerhalb des
   Stores. Empfehlung: Store-Signierung für das MSIX, MSI/ZIP bleiben bis dahin unsigniert.
2. MSIX-Paket im Release-Lauf (`msix`-Paket für Flutter oder `makeappx`), Identität aus dem
   Partner Center (Publisher, Package Family Name) als Repository-Variablen.
3. Store-Texte `docs/store/windows/` (de, en), Datenschutz-URL (`docs/privacy.md` veröffentlicht),
   Altersfreigabe, Screenshots.
4. Lokale KI im Store-Paket: Modelle als Download beim ersten Start (wie Android), nicht im Paket.
5. Doku: Installation über den Store in `docs/user/README.md`, Release-Prozess in
   `docs/releasing.md`.

**Abnahmekriterien.**
- [ ] Der Release-Lauf erzeugt ein MSIX, das `Windows App Certification Kit` ohne Fehler besteht.
- [ ] Die App ist im Microsoft Store veröffentlicht und startet nach Installation aus dem Store
      ohne SmartScreen-Warnung.
- [ ] Projektdateien öffnen per Doppelklick (Dateizuordnung `.jouleon` im MSIX).
- [ ] Die lokale KI lädt ihr Modell aus der Store-Version herunter und antwortet offline.
- [ ] Falls ein eigenes Zertifikat gewählt wird: MSI und alle `.exe`/`.dll` sind signiert,
      `signtool verify /pa` im Release-Lauf grün.

---

## v3.0.0 – Apple-Apps (macOS + iOS)

**Ziel.** Jouleon auf macOS (DMG, signiert und notarisiert) und iOS (App Store), ganz am Schluss
nach der fertigen Desktop-App.

**Ausgangslage.**
- Die Quellen `app/macos`, `app/ios` und die Podspecs liegen im Repository; die macOS- und
  iOS-Jobs in `ci.yml` und `release.yml` sind abgeschaltet (Kommentar oben in beiden Dateien).
  `scripts/package/package.sh` kennt `macos` noch.
- Offene technische Punkte aus früheren Läufen: llama.cpp auf Apple (Metal, OpenSSL in
  cpp-httplib), XCFramework für iOS.
- Die Touch-Bedienung (Schaltplan, Plots) und das Mobile-Layout aus v1.1/v2.2 sind die Basis
  für iOS.

**Arbeitspakete.**
1. macOS- und iOS-Jobs in CI wieder einschalten (nur `main` und Label `ci:full`, wegen der
   CI-Kosten), `cargo check --target aarch64-apple-ios -p jouleon-core` wieder in PR-CI.
2. macOS: universal2-Build, Signierung mit Developer-ID, Notarisierung, DMG im Release-Lauf;
   Secrets `APPLE_*` in `docs/releasing.md` beschreiben.
3. iOS: XCFramework des Rust-Kerns, Dateizugriff über den Dokument-Picker, Hintergrundrechnung
   im Rahmen der iOS-Grenzen, lokale KI (Modelle als Download, Größe prüfen).
4. TestFlight-Verteilung, App-Store-Texte `docs/store/ios/`, Datenschutz-Angaben.
5. Python-Wheel universal2 wieder im Release.

**Abnahmekriterien.**
- [ ] Release-Lauf erzeugt ein signiertes, notarisiertes DMG; es startet auf macOS 14+ ohne
      Gatekeeper-Warnung.
- [ ] Alle Flutter- und Rust-Tests laufen auf macOS grün (CI mit `ci:full`).
- [ ] Die iOS-App läuft in TestFlight auf einem iPhone: Projekt öffnen, rechnen, Ergebnis und
      Bericht; Schaltplan mit Touch bearbeiten.
- [ ] App-Store-Review bestanden.
