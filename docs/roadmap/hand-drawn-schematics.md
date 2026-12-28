# Plan: schematics from photos of hand-drawn circuits (v3.11.0 and v3.18.0)

As of 2026-12-27. Request and go from Lukas (2026-12-26). H0 to H3 and H5 are built (v3.11.0);
H4, the recognition without a cloud model, is v3.18.0 (planned as v3.12.0 until 2026-12-27, as v3.17.0 until 2026-12-28).

## Summary

- A photo of a circuit on paper becomes a normal own-circuit project that can be edited and
  simulated. If the circuit is one of the ten converter templates, a project of the template is
  offered instead, with its loss and temperature calculation.
- **Three parts with one job each.** An exchangeable recogniser reads the parts and the writing
  (the user by tapping, Claude after consent, later a model on the device). Plain Rust code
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
| H4 | #409 | Detector on the device | open (v3.18.0); waits for own sketches of Lukas |
| H5 | #410 | Recognise the converter templates | built, jouleon-io 5.1.0 |

## Measured

Photos of the public data set [CGHD](https://huggingface.co/datasets/lowercaseonly/cghd)
(CC BY 4.0). The reference nets were read from the photos before the program ran, never taken from
its output; the reader was Claude, not a person.

| What | Result |
|------|--------|
| Wires, part boxes given, photos of at most 1600 px | 127 of 135 nets right |
| Parts read by Claude Opus 5.6 (three photos, 91 parts) | all found, all of the right kind |
| Nets with the boxes Claude read (two of these photos) | 39 of 39 right |

Limits: few photos, one run each; the kinds were judged by the reader, because the data set has no
class for IGBTs and calls the six in one photo bipolar transistors; eight terminals of one photo
were not listed; Claude read them inside a working session, not through the
request the app sends. The photos were also used while the code was written, so other drawings can
turn out worse. Seven of the photos are tests in jouleon-io; all their nets are right, the eight
misses are in photos that are not stored there.

## Known limits

- Parts Jouleon does not have (bipolar transistors, thyristors, lamps, gates) become a question.
- Works best with a dark pen on white paper from straight above. Squared paper works if its lines
  are fainter than the pen.
- Gate wires are left out; the control of a switch is set in its properties.
- Two converters with the same parts (buck and boost with two switches) differ only in the side
  of the source. If that is not clear, both are offered.
- No recognition by the local language model and none in the web demo; tapping works everywhere
  the app runs.

## Privacy

The photo stays in memory and is neither saved in the project nor in Git. Before it is sent to
Claude the app asks, each time. It is drawn anew first, so that it holds no place, time or camera
data. Details: `docs/privacy.md` in jouleon-app.

## v3.18.0: recognition on the device (H4)

- Training data: CGHD and artificial sketches from the app's own symbols (CGHD has no IGBT and
  only one class for field-effect transistors).
- Model and weights under Apache-2.0 or MIT, for example RF-DETR (Nano to Large). No Ultralytics YOLO weights:
  they are AGPL and would block the commercial licence.
- Inference in plain Rust, on desktop and Android. It fills the same draft as Claude and the user,
  so nothing else changes.
- Target, to be confirmed with own sketches: no wrong connection without a question.
