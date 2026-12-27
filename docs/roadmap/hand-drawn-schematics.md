# Plan: schematics from photos of hand-drawn circuits (v3.11.0 and v3.12.0)

As of 2026-12-27. Request and go from Lukas (2026-12-26). H1 to H3 and H5 are in v3.11.0; H4, the
recognition without a cloud model, is built for v3.12.0. Open is H0 with sketches of Lukas.

## Summary

- A photo of a circuit on paper becomes a normal own-circuit project that can be edited and
  simulated. If the circuit is one of the ten converter templates, a project of the template is
  offered instead, with its loss and temperature calculation.
- **Three parts with one job each.** An exchangeable recogniser reads the parts and the writing
  (a small model on the device, the user by tapping, or Claude after consent). Plain Rust code
  follows the wires. The user confirms the result next to the photo.
- **Why not one model for all of it:** language models that see pictures read the parts of a
  circuit well and its connections badly, and a wrong connection looks just as convincing as a
  right one. The traced wires can be laid over the photo, where an error is seen.
- **Drawn is drawn.** Nothing is corrected or completed silently. A gap, a crossing without a dot,
  an open pin, a value that cannot be read, two readings that disagree: each is listed for the user
  to check, and the app asks once more before it takes over a circuit with open questions.
  Values that are not in the drawing are marked as starting values.
- **The AI never calculates** and is not needed: every step also works by hand, without a network.

## Where the code lives

| Step | Repository | Code |
|------|------------|------|
| Wires: grey picture and part boxes in, nets out | jouleon-io | crate `jouleon-sketch` (no I/O, no image library, no machine learning) |
| Parts: grey picture in, boxes with kind, first pin and score out | jouleon-io | crate `jouleon-sketch-parts` (own network in plain Rust, no I/O, no machine learning library), scripts in `training/` |
| Draft, handwritten values, questions, schematic laid out as on paper | jouleon-io | `src/sketch/` |
| Recognise the converter template of any schematic | jouleon-io | `src/recognise.rs` |
| Tool `propose_schematic`, request with a picture | jouleon-ai | `src/sketch.rs`, `src/tools/sketch.rs`, crate `jouleon-llm` |
| Photo, overlay, questions, consent | jouleon-app | `app/lib/src/features/sketch/`, `jouleon-ffi/src/sketch.rs` |

The project format stays at version 15: the photo and the draft are not stored.

## Steps

| Step | Issue | Content | State |
|------|-------|---------|-------|
| H0 | #405 | Measure on real sketches | first figures below; own sketches of Lukas open |
| H1 | #406 | Follow the wires, sketch draft | built, jouleon-io 5.1.0 |
| H2 | #407 | Review view in the app | built, jouleon-app 3.11.0 |
| H3 | #408 | Read the parts with Claude | built, jouleon-ai 3.12.0 and jouleon-app 3.11.0 |
| H4 | #409 | Detector on the device | built, jouleon-io 5.2.0 and jouleon-app 3.12.0 |
| H5 | #410 | Recognise the converter templates | built, jouleon-io 5.1.0 |

## Measured

Photos of the public data set CGHD; source and licence are in the
[README of the test photos](https://github.com/jouleon/jouleon-io/blob/main/jouleon-sketch/tests/data/README.md).
The reference nets were read from the photos before the program ran, never taken from
its output; the reader was Claude, not a person.

| What | Result |
|------|--------|
| Wires, part boxes given, photos of at most 1600 px | 127 of 135 nets right |
| Parts read by Claude Opus 5.6 (three photos, 91 parts) | all found, all of the right kind |
| Nets with the boxes Claude read (two of these photos) | 39 of 39 right |
| Parts found on the device, 188 photos of two people unknown to the training (3183 symbols) | 95 % found, 86 % with the right kind, 1.4 boxes per photo without a symbol |
| Parts found on the device, 149 photos of circuits unknown to the training (4720 symbols) | 92 % found, 85 % with the right kind, 2.6 boxes per photo without a symbol |
| Directions the device is sure of | 800 of 810 right |
| Questions about the found parts | 15 to 20 % of them are asked, which catches six of ten mistakes; 6 to 9 % of the others are wrong |
| Nets with the parts found on the device, no help (seven photos) | 83 of 91 right |

Limits: few photos, one run each; the kinds were judged by the reader, because the data set has no
class for IGBTs and calls the six in one photo bipolar transistors; eight terminals of one photo
were not listed; Claude read them inside a working session, not through the
request the app sends. The photos were also used while the code was written, so other drawings can
turn out worse. Seven of the photos are tests in jouleon-io; all their nets are right, the eight
misses are in photos that are not stored there. The thresholds of the recognition on the device were
chosen on the photos it is measured on, so its figures flatter a little. Details by kind of symbol:
[README of jouleon-sketch-parts](https://github.com/jouleon/jouleon-io/blob/main/jouleon-sketch-parts/README.md).

## Known limits

- Parts Jouleon does not have (bipolar transistors, thyristors, lamps, gates) become a question.
- Works best with a dark pen on white paper from straight above. Squared paper works if its lines
  are fainter than the pen.
- Gate wires are left out; the control of a switch is set in its properties.
- Two converters with the same parts (buck and boost with two switches) differ only in the side
  of the source. If that is not clear, both are offered.
- The recognition on the device does not read writing: names are numbered and values are entered by
  hand, or read by Claude. The local language model sees no pictures.
- The recognition on the device makes mistakes, and not all of them become a question: the result has to be
  compared with the photo. Weakest are switches, inductors, MOSFETs, IGBTs and voltage sources.

## Privacy

The photo stays in memory and is neither saved in the project nor in Git. Before it is sent to
Claude the app asks, each time. It is drawn anew first, so that it holds no place, time or camera
data. Details: `docs/privacy.md` in jouleon-app.

## Recognition on the device (H4)

- **Own network from scratch.** The first plan was to fine-tune a published detector (for example
  RF-DETR, Apache-2.0) on a computer with a graphics card. Instead, a network of 3.2 million weights is
  trained from random weights on the ink of the photo (paper, light and colour removed first). Line
  drawings need no knowledge from everyday photos, no weights of others are involved, the weights take
  3.3 MB, and the training runs in 2 h 40 min on four processor cores.
- **Data.** CGHD, the same photos with some symbols replaced by drawn IGBTs, MOSFETs and
  current sources (CGHD has no class for IGBTs and one for all field-effect transistors), and circuits
  drawn by a program. Source, authors and licence are in `training/README.md` of the crate and on the
  licence page of the app.
- **Held out.** All photos of two people and all circuits used for the wire tracing; the figures above are
  measured on them only.
- **Inference** is a few plain convolutions in Rust, the same on desktop, Android and in the web
  demo: about one second a photo on a desktop computer. No machine learning library.
- **It fills the same draft** as Claude and the user. A part the network is not sure of is a question.
- **What it cannot do** is in the limits above. That is why the result always stands next to the photo.
