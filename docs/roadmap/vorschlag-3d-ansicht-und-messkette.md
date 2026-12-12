# Vorschlag: 3D-Ansichten, Sensoren und Messkette – Jouleon und das NILM-Feldlabor

Stand: 11.12.2026. **Entschieden und begonnen** (siehe Abschnitt 8): Aufteilung C, alle fünf
Jouleon-Pakete A1 bis A5. A1 (Feldsonde), A3 (gesteuerte Quellen, Operationsverstärker),
A2 (Elektrostatik rotationssymmetrisch), A4 (Messketten-Blöcke) und A5 (3D-Ansicht in der
App) sind umgesetzt. Angefragt von Lukas aus dem NILM-Projekt.
Issues: Jouleon [#308](https://github.com/lki1354/Jouleon/issues/308) (allgemeiner Teil),
NILM_poc [#30](https://github.com/lki1354/NILM_poc/issues/30) (Feldlabor als eigene Anwendung).
Dieses Dokument legt die Möglichkeiten nebeneinander, empfiehlt eine davon und zerlegt sie in
Arbeitspakete. Die Entscheidungen von Lukas stehen in Abschnitt 8. `docs/strategy.md` und der Zeitplan bleiben unverändert.

## Kurzfassung

- **Frage:** Wie kommen die 3D-Simulationen und die Sensormodelle des NILM-Feldlabors nach
  Jouleon, oder ist eine eigene NILM-Anwendung besser, die Jouleon nutzt?
- **Empfehlung:** aufteilen. Jouleon bekommt fünf allgemeine Bausteine (Feldsonde,
  axialsymmetrische Elektrostatik, idealer Operationsverstärker, Messketten-Blöcke, 3D-Ansicht
  der 2D-Ergebnisse). Das Feldlabor bleibt eine eigene Anwendung für das NILM-Projekt, behält
  seine 3D-Ansichten und rechnet mit dem Jouleon-Kern als WebAssembly.
- **Kein 3D-Feldlöser.** Die Strategie schließt 3D ausdrücklich aus (§6, Risikotabelle §12).
  Der Vorschlag bleibt dabei: 3D heißt hier nur *Darstellung* von 2D- und
  rotationssymmetrischen Ergebnissen.

## 1. Ausgangslage

### 1.1 Was das Feldlabor heute kann

Das Feldlabor (`lki1354/NILM_poc`, `android-app/`) ist eine Android-App mit Kotlin-Hülle. Die
Simulationen laufen als lokale HTML-Seiten in einer WebView; die Physik steckt in rund 1 200
Zeilen JavaScript, die 3D-Darstellung in three.js (WebGL).

| Simulation | Physik | 3D-Ansicht | Art der Rechnung |
|---|---|---|---|
| Magnetfeld Rundleiter | B-Feld, Skineffekt (Bessel) | Leiter, Feldringe, Schnittplatte mit Stromdichte, Messpunkt | geschlossene Formel |
| Koax-Feldsonde | E-Feld Leiter gegen Kupferband, Koppelkapazität | Leiter, Band, radiale Feldlinien, Äquipotentialflächen | geschlossene Formel; Streufeld an den Bandkanten nur skizziert |
| Kapazitiver Spannungssensor | Plattenkapazitäten, Bias-Netzwerk, INA332, ADS131M04 | keine (Schaltplan als SVG) | Plattenformel, Übertragungsfunktion |
| CT220-Stromsensor | Feldkopplung, TMR-Sensor, RC, ADS131M04 mit Sinc3 | keine (Signalkette als SVG) | Näherungsformeln, Zeitschritt 5 µs |

### 1.2 Was schon übertragen ist

- Die drei Feldprobleme sind Referenzfälle in Jouleon
  (`tests/reference/field2d/feldlabor-*`, PR #304), geprüft gegen geschlossene Formeln.
  Befund dabei: Die App rechnet die Unsymmetrie ΔC des Kapazitivsensors mit einer
  Serienformel, die nur für eine schwebende obere Platte gilt. Im Sensor schirmt die obere
  Platte die untere ab. Für den idealen Plattenstapel des Referenzfalls (gleiche Flächen)
  ist ΔC 9,57-mal so groß wie nach der Serienformel; für die Geometrie der App ergibt die
  Feldstudie in NILM_poc (`jouleon-studies/`) 0,482 pF statt 0,051 pF, also das 9,4-Fache.
- Die Strommesskette ist ein Rust-Crate in NILM_poc (`nilm/crates/nilm-sensor`, PR 19 dort):
  ADS131M04 (Takt, Codes, Sinc3, Dezimation) und CT220 (Kopplung, Sensorpol, Rauschen,
  Sättigung, RC). Die Zahlen stimmen mit dem JavaScript der App überein.

### 1.3 Was Jouleon dafür heute fehlt (Stand v2.13.0, im Code nachgesehen)

| Lücke | Stand heute | Folge |
|---|---|---|
| Feldwert an einem Punkt | Feldbilder liefern Werte je Dreieck für die Anzeige; kein Werkzeug gibt B oder E an einer Koordinate zurück | Die Kopplung „Tesla je Ampere am Sensorort“ lässt sich nicht direkt abfragen |
| Elektrostatik rotationssymmetrisch | F4 gibt es nur eben (`require_planar` in `custom.rs`) | Ein Band endlicher Breite um einen Leiter oder eine runde Sensorplatte lässt sich nicht rechnen; das Streufeld an Kanten fehlt |
| Verstärker im Schaltungslöser | Elemente: R, L, C, Quellen, Schalter, Diode, IGBT, Transformator; keine gesteuerten Quellen, kein Operationsverstärker | Sensorverstärker (INA332), Integratoren und Regler lassen sich nicht abbilden |
| Sensor- und Wandlermodelle | keine | Was ein Regler oder Messgerät vom Strom wirklich sieht (Bandbreite, Rauschen, Abtastung, Faltung), fehlt |
| 3D-Darstellung | Feldbild als 2D-Dreiecksnetz mit Farbskala und Isolinien (`field_map_view.dart`) | Keine räumliche Ansicht |

## 2. Die Grundfrage: in Jouleon einbauen oder eigene Anwendung?

| | A: alles in Jouleon | B: eigene NILM-Anwendung, die Jouleon nutzt | **C: aufteilen (empfohlen)** |
|---|---|---|---|
| Idee | Feldlabor-Seiten als neue Seiten der Jouleon-App | Feldlabor bleibt, Jouleon bleibt unverändert | Allgemeines nach Jouleon, NILM-Spezifisches bleibt im Feldlabor |
| Passt zum Zweck von Jouleon | nein: ein bestimmtes Sensorboard und NILM-Presets gehören nicht in ein allgemeines Werkzeug für Leistungselektronik | ja | ja |
| 3D-Ansichten | müssten in Flutter neu gebaut werden | bleiben, wie sie sind (three.js) | bleiben im Feldlabor; Jouleon bekommt höchstens eine einfache eigene Ansicht |
| Nutzen für andere Jouleon-Anwender | gering | keiner | hoch: Feldsonde, Verstärker und Messkette braucht jede Stromregelung |
| Aufwand | hoch | mittel | mittel, in kleinen unabhängigen Paketen |
| Kopplung der Projekte | NILM-Änderungen brauchen Jouleon-Releases | lose | lose: das Feldlabor bindet eine feste Jouleon-Version ein |
| Lizenz | – | beide Repos AGPL-3.0-or-later plus kommerziell, gleicher Rechteinhaber: kein Hindernis | wie B |

**Empfehlung C.** Gründe:

1. Jouleon ist ein Werkzeug für Verluste und Felder in der Leistungselektronik. Ein CT220 an
   einem ADS131M04 ist eine Messaufgabe eines anderen Projekts. Die *Bausteine* darunter sind
   aber allgemein: Jeder Stromregler hat einen Sensor, einen Verstärker und einen Wandler.
2. Die 3D-Ansichten gibt es schon, sie laufen und sind auf das Sensorboard zugeschnitten. Sie
   in Flutter nachzubauen kostet Zeit und bringt dem NILM-Projekt nichts Neues.
3. Der Jouleon-Kern ist dafür gebaut, eingebettet zu werden: `jouleon-fem2d` hängt nur an
   `jouleon-core`, `spade`, `num-complex` und `serde`, alles reines Rust, und die CI prüft den
   Bau für WebAssembly und Android bei jedem PR.
4. Die Regel „Physik nur im Kern“ (AGENTS.md, Regel 1) bleibt in beiden Projekten erfüllt:
   Das Feldlabor zeigt an, gerechnet wird in Rust.

## 3. Empfohlene Aufteilung

| Baustein | Wohin | Warum |
|---|---|---|
| Feldwert am Messpunkt (B, E) | Jouleon (A1) | allgemein: Sensorplatzierung, Feldstärke an Isolationsstrecken |
| Elektrostatik rotationssymmetrisch | Jouleon (A2) | allgemein: Durchführungen, Ringe, Wicklungsenden |
| Gesteuerte Quellen, idealer Operationsverstärker | Jouleon (A3) | allgemein: Messverstärker, Regler, Treiber |
| Stromsensor und Wandler als Verhaltensblöcke | Jouleon (A4), Vorlage `nilm-sensor` | allgemein: was der Regler vom Drosselstrom sieht |
| 3D-Ansicht von 2D-Ergebnissen | Jouleon (A5), optional | anschaulich, aber kein neuer Rechenwert |
| CT220-, ADS131M04- und INA332-Werte, Presets der Architektur v7 | NILM-Feldlabor | bestimmte Bauteile eines bestimmten Boards |
| 3D-Ansichten Rundleiter und Koax-Sonde (three.js) | NILM-Feldlabor | vorhanden, bleiben |
| Kapazitivsensor-Kette | NILM (`nilm-sensor`, B1) | Board-spezifisch; nutzt die Kapazitäten aus Jouleon |
| Geräteerkennung, Schätzung, Tracker | NILM (`nilm/`) | hat mit Jouleon nichts zu tun |
| 3D-Feldlöser | nirgends | siehe Abschnitt 6 |

## 4. Teil A: Arbeitspakete für Jouleon

Jedes Paket ist für sich nützlich und einzeln prüfbar. Die Aufwände sind grobe Schätzungen in
Agenten-Tagen nach dem bisherigen Tempo, keine Zusagen.

### A1 Feldsonde (klein, etwa 1 Tag, Rolle fem2d + interfaces)

- **Was:** Die Feldwerkzeuge nehmen eine Liste von Punkten und geben dort die Feldgrößen
  zurück: B_x, B_y, |B| in T (F2, F3 als Zeiger), E_x, E_y, |E| in V/m und φ in V (F4), A_z in
  Wb/m. Mit einem Leiterstrom von 1 A ist |B| direkt die Kopplung in T/A.
- **Wozu:** Sensorplatzierung über Leiterbahn oder Stromschiene mit echter Geometrie
  (Leiterdicke, Rückleiter, Nachbarphase, Schirmblech), statt der drei Näherungsformeln des
  Feldlabors. In Jouleon selbst: Feldstärke an einem Isolationsabstand als Zahl.
- **Schnittstelle:** additives Feld `points: [[x, y], …]` an `field2d_extract_rl`,
  `field2d_capacitance` und `field2d_field_map`; Ergebnis `points[k]` mit Einheit je Feld.
  Die Werkzeug-Schemata sind Vertragsdateien (`tools.rs`), die Änderung ist rein additiv.
- **Prüfung:** µ0·I/(2πr) außerhalb eines Runddrahts (1 %), E(r) = U/(r·ln(b/a)) im Koaxialkabel
  (1 %), Wert im Leiterinneren gegen die Bessel-Lösung. P1-Elemente haben stückweise konstante
  Gradienten; die Sonde braucht deshalb eine Glättung (Mittel über die Nachbardreiecke) und
  eine dokumentierte Genauigkeit.
- **Umgesetzt (11.12.2026):** `jouleon_fem2d::probe`. Statt des Mittels über die
  Nachbardreiecke wird der Gradient zurückgewonnen: An jedem Knoten wird ein quadratisches
  Polynom an die Knotenpotenziale der Umgebung angepasst, nie über eine Materialgrenze oder
  eine Leiteroberfläche hinweg (Zhang und Naga 2005). Das ist etwa zehnmal genauer als der
  Elementgradient. Gemessen am Standardnetz: in Luft um den Runddraht 0,18 % im Mittel und
  1,2 % am schlechtesten Punkt (direkt an der Leiteroberfläche; ab 0,3 Radien Abstand unter
  0,5 %), im Leiter 1 bis 1,4 % des Oberflächenfelds bis a/δ = 1,4 und bis 5 % in der
  Skinschicht bei a/δ = 6 bis 20, im Koaxialkabel bis 2,0 % am Innenleiter; nach einer
  Verfeinerung 1,4 % in der Skinschicht, sonst unter 1 %. Die Toleranzen der Referenzfälle
  `probe-*` sind 0,75 % in Luft, 2 % am gekrümmten Leiter und im Leiter mit Skineffekt, 1 %
  im Leiter bei Gleichstrom. Nur ebene Modelle.

### A2 Elektrostatik rotationssymmetrisch (mittel, etwa 2 Tage, Rolle fem2d)

- **Was:** F4 in r-z-Koordinaten, Kapazitätsmatrix in F (ganzer Körper, nicht je Meter), als
  Vorlage und im freien Geometriemodell. Der axialsymmetrische Unterbau ist für F2, F5 und F6
  schon da.
- **Wozu:** Band endlicher Breite um einen Leiter (die Koax-Sonde samt Streufeld an den
  Kanten), runde Platten, Ringe, Durchführungen. Für Jouleon: Wicklungskapazitäten von
  Rundspulen.
- **Prüfung:** konzentrische Kugeln C = 4πε·ab/(b − a) (0,5 %), langes Koaxialstück gegen
  2πε·l/ln(b/a), Plattenkondensator mit Schutzring gegen ε·A/d.
- **Umgesetzt:** `jouleon_fem2d::electrostatics::axisymmetric_capacitance_matrix` und
  `axisymmetric_potential` (Steifigkeit mit 2π·r̄ je Dreieck, für P1 exakt),
  `BuiltModel::axisymmetric_electrostatic_problem` und
  `probe::probe_electrostatic_axisymmetric`. Die Feldsonde spiegelt an der Achse die
  Stützstellen nach −r (φ ist gerade in r), aber nur, wenn der eigene Bereich die Achse
  berührt (sonst läge das Spiegelbild über einem dünnen Leiter auf der Achse), damit ist E_r auf der Achse 0; ohne Spiegelung
  lag E_r dort um 0,66 % von |E| daneben. Werkzeug: `field2d_capacitance` mit `template:
  "custom"` und einem axialsymmetrischen Modell liefert `c_matrix_f` (F) und `energy_j` (J je
  V²) für den ganzen Körper und Punktwerte als `r_m`, `z_m`, `e_r_v_per_m`, `e_z_v_per_m`.
  Geprüft: Kugeln konvergieren mit h² (Fehler 2,2e-3, 6,7e-4, 1,9e-4), geschichtete Kugeln
  (Reihenschaltung) 3e-4, Zylinder mit isolierenden Stirnflächen 1,2e-4, Plattenkondensator mit
  Schutzring und Deckel gegen Maxwells Formel (Treatise §201) 7,6e-5, Feld zwischen den Kugeln an fünf Winkeln (Pole
  eingeschlossen) 1e-3. Referenzfälle `field2d/custom-axisym-spheres-c` und
  `custom-axisym-cylinder-c`. **Nicht enthalten:** eine eigene Vorlage (das freie Modell deckt
  Kugeln, Zylinder, Scheiben ab). Die App rechnet F4 axialsymmetrisch seit A5 (siehe dort). Nahe der Achse ist der Fehler von φ und E
  größer (das Gewicht 2π·r ist dort klein, die Ordnung bleibt h²), ein Punkt auf der Achse
  braucht ein feineres Netz.

### A3 Gesteuerte Quellen und idealer Operationsverstärker (mittel, etwa 2 Tage, Rolle core-solver)

- **Was:** neue Elemente im MNA-Löser: spannungsgesteuerte Spannungsquelle (VCVS),
  spannungsgesteuerte Stromquelle (VCCS) und idealer Operationsverstärker (Nullor), dazu ein
  Operationsverstärker mit endlicher Verstärkung und einem Pol als Zusammenschaltung.
  Schaltplan-Symbole und SPICE-Import (`E`, `G`) folgen in einem zweiten Schritt.
- **Wozu:** Messverstärker und Integratoren (INA332 im Kapazitivsensor, Rogowski-Integrator),
  in Jouleon außerdem Regler und Treiberstufen in eigenen Schaltungen.
- **Vertrag:** neue Varianten im öffentlichen `Element`-Enum sind additiv; das Projektformat
  braucht für gespeicherte Schaltpläne eine neue Version mit Migration.
- **Prüfung:** invertierender Verstärker −R2/R1, Integrator (Rampe bei Gleichspannung),
  Differenzverstärker mit Gleichtaktunterdrückung aus den Widerstandsverhältnissen,
  Tiefpass erster Ordnung bei endlicher Bandbreite.
- **Abgrenzung:** Issue #303 (singuläre Matrix bei Maschen aus C und Spannungsquellen) ist ein
  eigener Fehler; ein idealer Verstärkerausgang an einer Kapazität kann ihn auslösen, deshalb
  #303 vorher oder zusammen lösen.
- **Umgesetzt (11.12.2026):** `ElementKind::Vcvs`, `Vccs` und `OpAmp` (Nullor) in
  `jouleon_core::circuit`, dazu `Circuit::op_amp_single_pole` (Leerlaufverstärkung, GBW,
  Ausgangswiderstand, aus Elementen zusammengesetzt). Alle Analysen rechnen sie;
  `transient_simulate` nimmt die Arten `vcvs`, `vccs` und `op_amp`. Referenzfälle
  `transient/opamp-integrator`, `opamp-difference-amplifier` und `opamp-single-pole-step`.
  Grenzen: keine Versorgungsschienen (kein Begrenzen, keine Anstiegsgeschwindigkeit; der
  ideale Verstärker unterscheidet Gegen- und Mitkopplung nicht, Komparator und Schmitt-Trigger
  gehen also nicht). Schaltplan-Symbole, SPICE `E`/`G` und das Projektformat sind noch offen.
- **#303 gelöst (11.12.2026):** Maschen nur aus Kapazitäten, Spannungsquellen, VCVS und dem
  virtuellen Kurzschluss eines idealen Verstärkers rechnet `transient_simulate` jetzt:
  kapazitiver Teiler an einer Quelle, Teilkapazitäten einer Kapazitätsmatrix, Differenzierer
  und Ladungsverstärker (der Kapazitivsensor). Startwerte, die zum Maschensatz nicht passen,
  und Sprünge einer Quelle in der Masche gleichen die Ladungen sofort aus. Referenzfälle
  `transient/capacitive-divider-sine`, `capacitive-divider-pulse` und
  `opamp-charge-amplifier`. Nicht gelöst bleiben: eine Lastkapazität direkt am Ausgang eines
  idealen Verstärkers, dessen Ausgangsspannung über Widerstände festliegt (invertierender
  Verstärker; mit `a_ol` und `gbw` geht es), und eine Masche über einen idealen Schalter
  (`r_on` = 0).

### A4 Messketten-Blöcke (mittel, etwa 2–3 Tage, Rolle core-solver + interfaces)

- **Was:** ein Modul `jouleon_core::measurement` mit zwei Verhaltensblöcken, die ein
  berechnetes Signal nachbearbeiten:
  - **Sensor:** Empfindlichkeit, Offset, Bandbreite (ein Pol), Rauschen über die Bandbreite,
    linearer Bereich mit Klemmen. Deckt Shunt mit Verstärker, Hall- und TMR-Sensor und
    Stromwandler als Verhalten ab.
  - **Wandler:** Abtastrate, Auflösung und Vollausschlag, Quantisierung, Sinc-Filter der
    Ordnung N mit Dezimation, Faltungsfrequenz.
  Vorlage ist `nilm-sensor` (gleicher Rechteinhaber, gleiche Lizenz), verallgemeinert: keine
  Bauteilnamen, alle Werte als Parameter.
- **Wozu:** Was sieht der Regler vom Drosselstrom? Wie viel Schaltrippel faltet bei gegebener
  Abtastung ins Nutzband? Reicht die Auflösung für die Verlustmessung? Das sind Fragen aus der
  Leistungselektronik, nicht nur aus NILM.
- **Regeln:** `jouleon-core` hat keine Zufallsquelle als globalen Zustand; das Rauschen kommt
  wie in `nilm-sensor` über eine übergebene Folge oder einen Startwert. Bauteilwerte aus
  Datenblättern kommen nicht in die Bibliothek ohne Quelle (Regel 9); die Blöcke haben nur
  `example-*`-Vorgaben.
- **Prüfung:** die geschlossenen Formen aus den `nilm-sensor`-Tests (Sinc³-Nullstellen bei
  k·f_DATA, Betrag sinc(fT)³ und Laufzeit 1,5·T, Grundwelle nach zwei Tiefpässen), dazu neu
  die Rauschbandbreite eines Pols π/2·f_bw und das Quantisierungsrauschen LSB/√12.
- **Umgesetzt:** `jouleon_core::measurement` mit `Sensor` (Empfindlichkeit, Offset, ein Pol
  mit exakter Integration für stückweise lineare Eingänge, Rauschen als exakt abgetasteter
  Ornstein-Uhlenbeck-Prozess, Eingangsbereich und Ausgangsschienen), `Converter` (Sinc der
  Ordnung 0 bis 5 als gleitende Mittel über T, Dezimation, Quantisierung, Rauschen, Faltung),
  `MeasurementChain` (Kette, Gesamtrauschen nach dem Filter, Antwort) und `GaussianNoise`
  (Startwert, kein globaler Zustand). Werkzeug `measurement_chain` für Assistent und MCP; nimmt
  auch Verläufe mit veränderlicher Schrittweite aus `transient_simulate`. Geprüft: Betrag
  sinc(fT)^N und Laufzeit N·T/2 im Zeitbereich (N = 1 bis 3), Nullstellen, Pol mit Phase,
  Rauschbandbreiten f_data/2, f_data/3, 11/40·f_data, LSB/√12, Grundwelle und gefalteter
  Rippel durch die ganze Kette. Referenzfälle `measurement/sinc3-tone` und
  `current-sensor-ripple-alias`. Mit Sensorrauschen muss der Zeitschritt h ≤ τ/4 sein (sonst
  mittelt der Wandler die lineare Interpolation des Rauschens und es fällt zu hoch aus; das
  Physik-Review fand bis Faktor 2,5); das Werkzeug wählt das Raster dann selbst. **Nicht enthalten:** Faltung am Modulatortakt OSR·f_data
  (das Sinc ist zeitkontinuierlich modelliert), Ratiometrie, Übersprechen und Geometrie des
  CT220 (bleiben in `nilm-sensor`); `nilm-sensor` auf die Jouleon-Blöcke umstellen ist ein
  eigener Schritt im NILM-Projekt.

### A5 3D-Ansicht der 2D-Ergebnisse (mittel, etwa 2–3 Tage, Rolle flutter-app; optional)

- **Was:** eine räumliche Ansicht eines vorhandenen Feldergebnisses, ohne neue Rechnung:
  - ebenes Modell: Querschnitt um die Länge `length_z` ausgezogen, Feldbild auf der
    Stirnfläche, Leiter als Körper;
  - rotationssymmetrisches Modell: Querschnitt um die Achse gedreht, mit Aufschnitt (z. B.
    270°), Feldbild auf den Schnittflächen;
  - Kamera drehen und zoomen, dieselben Farbskalen und Einheiten wie das 2D-Feldbild.
- **Umsetzung, drei Möglichkeiten:**

  | Weg | Stand (geprüft 11.12.2026 auf pub.dev) | Bewertung |
  |---|---|---|
  | Eigene Projektion mit `CustomPainter` und `drawVertices`, Tiefensortierung der Dreiecke | keine neue Abhängigkeit; so zeichnet die App das Feldbild schon | **Empfohlen für den Anfang.** Läuft überall (Desktop, Android, Web) und auch im PDF-Bericht. Grenze: Tiefensortierung statt Tiefenpuffer, bei sich durchdringenden Flächen sichtbar |
  | `flutter_scene` 0.24 (MIT) auf Flutter GPU | läuft laut Paketseite auf allen Plattformen; vor 1.0, Brüche zwischen Minor-Versionen; Flutter GPU muss je Plattform eingeschaltet werden; Windows- und Linux-Release ab Flutter 3.47.1 | Ausweichweg, wenn die Tiefensortierung nicht reicht. Vorher einen Tag ausprobieren |
  | `three_js` 0.3.0 (MIT, Dart-Port von three.js über ANGLE) | Linux nur mit Flutter unter 3.27, mehrere bekannte Fehler je Plattform | scheidet aus, die App braucht Flutter 3.47 |

- **Regel:** Die 3D-Geometrie ist Darstellung und entsteht in der App; alle Zahlen kommen
  unverändert aus dem Kern.
- **Offen:** ob Jouleon diese Ansicht überhaupt braucht, wenn das Feldlabor seine eigene
  behält (Entscheidung 3 in Abschnitt 8).
- **Umgesetzt (11.12.2026):** `app/lib/src/widgets/field_3d_view.dart` mit `CustomPainter`
  und `drawVertices`, ohne neue Abhängigkeit. Umschalter „2D | 3D“ an allen vier Feldbildern
  (Vorlagen, Thermisch, eigenes Modell, Gmsh). Eben: Querschnitt um l_z ausgezogen (Ergebnisse
  je Länge um die Größe des Querschnitts; unpassende Längen werden für die Ansicht auf
  0,05–3 × Querschnitt begrenzt und so beschriftet), Feldbild auf den Stirnflächen, Wände
  entlang der offenen Kanten in der Farbe des angrenzenden Dreiecks (das ebene Feld ändert sich
  in z nicht). Rotationssymmetrisch: um die Achse gedreht, 270°, Feldbild auf beiden
  Schnittflächen, Mantelflächen in der Farbe des angrenzenden Dreiecks. „Umgebung
  ausblenden“ lässt die Bereiche weg, die den äußeren Rand berühren (Kanten auf der Achse
  zählen nicht), so stehen Leiter und Kerne frei. Rückseiten werden verworfen, der Rest nach
  Tiefe sortiert. Dazu F4 rotationssymmetrisch im Editor für eigene Modelle (Kapazität des
  ganzen Körpers in F; Brücke ruft die A2-Funktionen, Test gegen Kugelkondensator nach Gauß
  in Rust und in Dart). Gmsh-F4 bleibt eben. Keine Messwertanzeige in 3D (Werte im 2D-Bild).

### Reihenfolge

A1 → A3 → A2 → A4 → A5. A1 bis A3 hängen nicht voneinander ab und könnten parallel laufen.
A4 wird mit A3 runder (Sensor mit Verstärker), braucht es aber nicht. Zusammen etwa 9–11
Agenten-Tage; ein eigener Meilenstein (Vorschlag: „Messkette und Feldsonde“) erst nach der
Entscheidung.

## 5. Teil B: Das Feldlabor als eigene Anwendung, die Jouleon nutzt

### 5.1 Zielbild

```
 Feldlabor (Android-App, später dieselben Seiten im Browser)
 ├─ Kotlin-Hülle, WebView                      bleibt
 ├─ HTML/CSS, Bedienung, SVG-Schaltpläne       bleibt
 ├─ three.js 3D-Ansichten                      bleibt, zeichnet künftig echte Felder
 └─ Physik: JavaScript  ──ersetzt durch──▶  nilm-lab-wasm (ein WebAssembly-Modul)
                                              ├─ nilm-sensor      Messketten (CT220, Kapazitivsensor, ADS131M04)
                                              └─ jouleon-fem2d    Felder: Kapazitäten, B am Sensorort
                                                 jouleon-core
```

Die App rechnet danach nichts mehr selbst. Was sie anzeigt, ist dieselbe Physik, die im
Simulator (`nilm-sim`), in der Schätzung und in den Tests läuft.

### 5.2 Wie das Feldlabor Jouleon einbindet

| Weg | Wie | Bewertung |
|---|---|---|
| **Rust-Abhängigkeit auf einen Git-Tag** | `jouleon-fem2d = { git = "…/Jouleon", tag = "v2.13.0" }` in `nilm/` | **Empfohlen.** Live-Rechnung in der App, feste Version, Aktualisierung bewusst. Jouleon ist privat: Die CI von NILM_poc braucht einen Deploy-Key mit Lesezugriff |
| Vorab berechnete Tabellen | Jouleon (CLI oder MCP) rechnet beim Bau Kopplungen und Kapazitäten über ein Raster, die App interpoliert | einfachster Anfang ohne Zugriffsfrage; nur für feste Geometrie-Familien, keine freie Eingabe |
| MCP zur Laufzeit | App spricht mit einem Jouleon-Prozess | nur am Desktop, auf Android kein Server; scheidet für die App aus, bleibt für Studien am Rechner |

### 5.3 Arbeitspakete (Einzelheiten in NILM_poc #30)

| Paket | Inhalt | Braucht Jouleon |
|---|---|---|
| B1 | Kapazitivsensor-Kette nach `nilm-sensor` portieren, mit C_p1 aus der Feldlösung statt der Serienformel | nein (Werte aus dem Referenzfall) |
| B2 | WebAssembly-Modul `nilm-lab-wasm` bauen (wasm-bindgen), CI-Schritt, Größe messen | nein |
| B3 | CT220- und ADC-Seite rufen das Modul auf statt `ct220-physics.js` und `ads131m04.js` | nein |
| B4 | `jouleon-fem2d` einbinden; Kopplung T/A am Sensorort für echte Geometrien | ja, am besten mit A1 |
| B5 | Koax-Sonde und Kapazitivsensor rechnen Kapazität und Feld live; 3D-Ansicht zeichnet das echte Feld samt Streufeld | ja, am besten mit A2 |
| B6 | Dieselben Seiten im Browser ausliefern | nein |

B1 bis B3 können sofort beginnen und hängen von keiner Jouleon-Änderung ab. Geschätzt etwa
4–5 Agenten-Tage für B1–B3, weitere 3–4 für B4–B6.

### 5.4 Was das dem NILM-Projekt bringt

- Eine Implementierung der Messkette statt zwei (JavaScript in der App, Rust im Simulator).
- Der Fehler in der Kapazitivsensor-Formel verschwindet an der Quelle.
- Sensorplatzierung mit echter Geometrie: Leiterbahn mit Dicke, Rückleiter im Kabel,
  Nachbarphase, Abschirmung.
- Die App bleibt klein und unabhängig von Jouleon-Releases.

## 6. Echter 3D-Feldlöser: bewusst nicht Teil des Vorschlags

Die Strategie sagt in §6 „3D ist bewusst nicht Ziel“ und in der Risikotabelle „3D ausdrücklich
nicht geplant“. Der Vorschlag ändert das nicht, aus diesen Gründen:

- **Aufwand:** Ein 3D-Wirbelstromlöser braucht einen Tetraeder-Vernetzer (der 2D-Vernetzer
  `spade` kann das nicht; ein eigener wäre ein Projekt für sich), Kantenelemente statt der
  heutigen Knotenelemente, vorkonditionierte iterative Löser und eine Körper-Geometrieeingabe.
  Das ist nach meiner Einschätzung mehr Arbeit als das heutige 2D-Modul insgesamt.
- **Rechenzeit:** 3D-Modelle liegen schnell bei Millionen Unbekannten. Das Ziel „Sekunden auf
  Laptop und Tablet“ (§6, §6.7) wäre nicht zu halten.
- **Bedarf:** Die Feldlabor-Fälle sind eben oder rotationssymmetrisch. Was heute fehlt
  (Streufeld am Band, endliche Platten), löst A2 in 2D.

Wenn später ein Fall auftaucht, der sich weder eben noch rotationssymmetrisch nähern lässt
(z. B. ein Sensor schräg über einer Leiterbahnecke), ist der pragmatische Weg ein externer
3D-Löser als eigenes Programm mit Dateiaustausch, so wie Gmsh heute. Eine Änderung der
Strategie entscheidet nur Lukas.

## 7. Risiken

| Risiko | Gegenmaßnahme |
|---|---|
| A3 berührt das Projektformat (neue Elemente im gespeicherten Schaltplan) | Elemente zuerst nur im Kern und in den Werkzeugen, Format-Version mit Migration als eigener Schritt |
| Feldsonde auf P1-Elementen ist an Kanten und Ecken ungenau | Glättung, Genauigkeit dokumentieren, Referenzfälle abseits von Kanten; P2-Elemente stehen als spätere Verbesserung schon in §6.3 |
| 3D-Ansicht mit Tiefensortierung zeigt Fehler bei verschachtelten Körpern | Aufschnitt-Darstellung mit wenigen konvexen Teilen; sonst `flutter_scene` nach einem Probetag |
| WebAssembly-Modul im Feldlabor wird groß | nur `jouleon-fem2d` und `jouleon-core` einbinden, nicht `jouleon-ffi` (der ganze Web-Kern hat etwa 9,4 MB); Größe in B2 messen |
| Privates Jouleon-Repo in der CI von NILM_poc | Deploy-Key mit Lesezugriff, oder zuerst der Tabellen-Weg |
| Zwei Kopien der Messketten-Physik (`nilm-sensor` und A4) | A4 als die allgemeine Fassung bauen; `nilm-sensor` nutzt sie danach und behält nur die Bauteilwerte |

## 8. Entscheidungen für Lukas

1. **Aufteilung:** C wie empfohlen, oder alles in Jouleon (A), oder Jouleon unverändert lassen (B)?
   **Entschieden am 11.12.2026: C.**
2. **Jouleon-Pakete:** welche von A1 bis A5, in welcher Reihenfolge, als eigener Meilenstein?
   **Entschieden am 11.12.2026: alle fünf**, je ein PR, in der Reihenfolge A1, A3, A2, A4, A5.
   A1 ist umgesetzt (`jouleon_fem2d::probe`, `points` an `field2d_extract_rl`,
   `field2d_capacitance` und `field2d_field_map`), A3 ebenfalls (`vcvs`, `vccs`, `op_amp` im
   Schaltungslöser und in `transient_simulate`), A2 ebenso (axialsymmetrische Modelle in
   `field2d_capacitance`, Template `custom`) und A4 (`jouleon_core::measurement`, Werkzeug
   `measurement_chain`).
3. **3D-Ansicht in Jouleon (A5):** gewünscht, obwohl das Feldlabor seine eigene behält?
   **Entschieden am 11.12.2026: ja.**
4. **Einbindung im Feldlabor:** Jouleon live als Rust-Abhängigkeit (Deploy-Key nötig) oder
   zuerst nur vorab berechnete Tabellen?
5. **Strategie:** Bleibt „3D ist bewusst nicht Ziel“ unverändert? (Empfohlen: ja.)

## Verweise

- Strategie: [strategy.md §6](../strategy.md#6-elektrodynamische-feldsimulation-in-2d), Risiken §12
- Referenzfälle: [`tests/reference/field2d/`](../../tests/reference/field2d/README.md)
  (`feldlabor-round-wire-skin`, `feldlabor-wire-band-c`, `feldlabor-capsense-stack-c`)
- NILM_poc: `android-app/` (Feldlabor), `nilm/crates/nilm-sensor` (Messkette in Rust)
- Maschen aus Kapazitäten und Spannungsquellen im Schaltungslöser: #303 (gelöst)
- 3D in Flutter: [flutter_scene](https://pub.dev/packages/flutter_scene),
  [three_js](https://pub.dev/packages/three_js)
