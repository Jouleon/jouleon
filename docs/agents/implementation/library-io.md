# Implementation instructions: `jouleon-library` and `jouleon-io`

Role: `library-io`. Owned paths: the repository [jouleon/jouleon-library](https://github.com/jouleon/jouleon-library)
(moved out in R3, #322) and the repository [jouleon-io](https://github.com/jouleon/jouleon-io)
(with `jouleon-surrogate` in its folder `jouleon-surrogate/`; moved out in R4, #323). Paths below
are relative to the root of the repository they name.
Background: [strategy §9](../../strategy.md#9-data-and-formats).

## `jouleon-library` – component data

Today: a few generic example MOSFETs compiled into the binary. Plan: SQLite database (bundled,
offline), import of datasheet values and curves, Foster/Cauer data, signed library packages.

Rules:

- **Data integrity first.** Every record has `source` (datasheet title, manufacturer document
  number, revision, page/figure) and `extracted_by` (`manual`, `ai-import` + reviewer). Records
  without a source are only allowed as `generic-*` example parts and must say so in the description.
- **Never invent values for a real part number.** If a value is missing, leave it `None` and let
  the model report a clear error. An agent that cannot get a datasheet does not add the part.
- Curves (E_on(I), R_DS(on)(T_j), Z_th(t)) are stored as sampled tables with units and test
  conditions (V, R_G, T_j). Interpolation lives in `jouleon-core`, not here.
- The library maps records to `jouleon-core` parameter structs (`MosfetParams`, `Foster`, …). Keep
  that mapping in one module per device class and test it.
- SQLite: use `rusqlite` with the `bundled` feature (builds on all platforms). Schema changes come
  with a migration and a test that opens a database of the previous version.
- Verification: for each new device class, a test that reproduces one datasheet curve point from the
  stored table within the stated tolerance.

## `jouleon-io` – project file and import/export

Today: versioned JSON project for the buck example. Plan: `.jouleon` = ZIP with `project.json`
(circuit, parameters, thermal network, field models) and binary results; CSV/HDF5 export; SPICE
netlist subset import; Z_th CSV import.

Rules:

- **Schema version** is an integer in the file. Any change to the serialised shape bumps it and
  adds a migration `vN → vN+1` plus a test with a stored example file of version N in
  `tests/data/` of jouleon-io. Old files must keep opening.
- Reading is strict about units and types, tolerant about unknown extra fields (forward compat).
- Import parsers return precise errors with line/column. Fuzz-like tests with malformed input
  (empty file, truncated, wrong units) must not panic.
- No physics in `io`: it converts files to core structs and back. A round trip
  `core struct → file → core struct` must be lossless (test with `assert_eq!`).
- Large results: stream, don't load everything; keep the file format independent of the solver's
  in-memory layout.

## Done means

`scripts/check.sh` passes; schema/migration tests exist for format changes; every new library
record has a source; round-trip tests for every new file element.
