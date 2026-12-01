# Praxistest (Issue #153): Ablauf für Lukas

Eine Checkliste für den Praxistest mit Version 2.2.0, etwa 1 bis 2 Stunden. Gefundene Fehler
bitte als eigenes Issue (Label `bug`) oder im Projekt-Thread melden, mit Projektdatei, falls
möglich.

## Desktop (Windows oder Linux)

1. Installieren: MSI oder AppImage aus dem Release; der erste Start zeigt die Projekt-Seite.
2. Vorlagen-Projekt: Buck mit echten Werten eines eigenen Wandlers anlegen, „Berechnen“,
   Verlustbilanz plausibel? Bericht als PDF exportieren und durchsehen.
3. Eigene Schaltung (neu in 2.2):
   - Datei › Neu › „Schaltung aus dem Schaltplan-Editor übernehmen“ oder SPICE-Netzliste.
   - Unter „Bauteile“ für jeden MOSFET/IGBT ein Bibliotheksbauteil wählen.
   - „Thermik“ auf „Gekoppelt“, R_th je Bauteil eintragen, „Berechnen“: Verluste und T_j
     ansehen, mit der eigenen Erwartung oder Messung vergleichen.
   - Einen Sweep (z. B. Lastwiderstand oder Umgebungstemperatur) anlegen und rechnen.
   - Bericht als PDF exportieren.
4. 2D-Feld: ein Feldbild mit etwa 10 000 Dreiecken rechnen und beim Zoomen/Verschieben auf
   ruckelfreie Darstellung achten (Bildzeit auf echter GPU, #144).

## Android (Pixel 10 Pro)

1. APK installieren, ein Projekt öffnen und rechnen.
2. Schaltplan (neu in 2.2, unten „Schaltplan“): Symbol aus der Leiste tippen, in die Fläche
   tippen; Bauteil mit einem Finger verschieben; mit zwei Fingern zoomen; Leitung zeichnen und
   mit Doppeltippen oder ✓ beenden; „Eigenschaften“ und „Simulation“ unten umschalten.
   Ist alles mit dem Finger gut treffbar?

## Optional

- Messdaten (Verluste oder Temperaturen eines realen Wandlers) für eine erste Validierung:
  Projektdatei und Messwerte ins Issue.
- FEMM-Lauf des Stromschienen-AC-Falls (BETA-VER-01).

## Rückmeldung

Pro Punkt: passt / passt nicht (mit kurzer Beschreibung). Was fehlt oder umständlich ist, kommt
als Wunsch in den Projekt-Thread.
