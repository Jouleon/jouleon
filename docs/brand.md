# Jouleon brand mark

![Jouleon](../assets/logo.svg)

## The mark

The mark is the heating curve of a thermal RC network, the model Jouleon uses for
junction temperatures (Foster/Cauer). The pale stroke is the steep start while the loss
power P = I²·R charges the thermal capacitance; the amber tail is the approach to the
steady-state temperature. The hook at the start turns the curve into a **J** and into an
integral sign: the Joule energy E = ∫P dt.

It is the counterpart of the CERETAU mark (an RC *decay* curve) from the same app family.

## Family rules

Jouleon belongs to Lukas's app family (RIEVADT, EifR, QED Tutor, CERETAU). The rules come
from CERETAU's ADR-0003 and ADR-0004 (`lki1354/lubrain`, `docs/adr/`):

- One solid tile, 512 × 512 with corner radius 112 (21.9 %).
- Two strokes, 54 px wide with round ends: the shared pale stroke `#F5F1E6` and one
  accent. The mark group is inset with `scale(0.86)` around the centre.
- Every tile has CIE L\* ≈ 22 and C\* 12–15; every accent L\* 68–70 and C\* 35–55.
  Only the hue tells the apps apart.
- The mark must still read at 16 px and must not look like a checkmark.
- Paper (light background) `#F7F3E8`; on paper the accent is darkened to at least 3:1.

## Colours

| Role | Value | CIE LCh | Contrast |
|------|-------|---------|----------|
| Tile (indigo) | `#2C3449` | L 22, C 14, h 280 | pale stroke 11.0:1 on it |
| Pale stroke | `#F5F1E6` | shared by the family | |
| Accent (amber, glowing heat) | `#D0A14D` | L 69, C 50, h 80 | 5.2:1 on the tile |
| Accent on paper | `#A27724` | L 54, C 50, h 80 | 3.6:1 on paper |
| Paper | `#F7F3E8` | shared by the family | tile as ink 11.2:1 |

The tile hue (indigo, electric) and the accent hue (amber) were free in the family:
CERETAU is brown/teal, QED Tutor green/copper, RIEVADT and EifR use an orange accent.

## Files

- `assets/logo.svg`: the master (dark tile). Edit only this file.
- `assets/logo-paper.svg`: the mark for light backgrounds, without tile.
- `assets/logo.png`, `assets/logo-mark.svg` and all app icons (Android incl. adaptive icon,
  iOS, macOS, Windows) are generated:

```bash
pip install cairosvg pillow
python3 assets/generate_icons.py
```

After a change to the artwork, re-measure `MARK_BOX` and `MARK_CIRCLE` in the script.
