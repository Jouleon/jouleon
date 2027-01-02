# Jouleon project format (`.jouleon`), version 24

Version 24 is the project format of Jouleon 3.17.7 (version 23: Jouleon 3.17.2, version 22: Jouleon 3.17.1, version 21: Jouleon 3.17.0, version 20: Jouleon 3.16, version 19: Jouleon 3.15.1, version 18: Jouleon 3.15.0, version 17: Jouleon 3.13, version 16: Jouleon 3.12, version 15: Jouleon 3.10, version 14: Jouleon 3.6, version 13: Jouleon 2.11, version 12: Jouleon 2.10, version 11: Jouleon 2.3); version 7 was the format of Jouleon 1.x.
Version 8 (Jouleon 2.0) adds three optional sections (see [Version 8 additions](#version-8-additions-jouleon-2x)),
version 9 (Jouleon 2.1) the own-circuit study and version 10 (Jouleon 2.2) its library parts,
thermal coupling and sweep (see [Version 9 and 10 additions](#version-9-and-10-additions-jouleon-21-and-22)),
version 11 (Jouleon 2.3) seven new converter templates and a stored schematic on every
template study (see [Version 11 additions](#version-11-additions-jouleon-23)),
version 12 (Jouleon 2.10) the transformer and lifetime keys, version 13 (Jouleon 2.11) the
multi-parameter `sweep` section (see [Version 13 additions](#version-13-additions-jouleon-211)),
version 14 (Jouleon 3.6) the controller script of an own circuit (see
[Version 14 additions](#version-14-additions-jouleon-36)), version 15 the inductor of more
converters and the series resistance of the output capacitor (see
[Version 15 additions](#version-15-additions)), version 16 the EMC analysis of an own circuit
(see [Version 16 additions](#version-16-additions)), version 17 the EMC filter (see
[Version 17 additions](#version-17-additions)), version 18 the estimate of the radiated emission
(see [Version 18 additions](#version-18-additions)), version 19 its currents from the schematic
(see [Version 19 additions](#version-19-additions)), version 20 non-linear inductors and capacitors, the
thermal network in the schematic and temperatures over time (see [Version 20 additions](#version-20-additions)),
version 21 more outputs of the controller, the thyristor and the frequency response (see
[Version 21 additions](#version-21-additions)), version 22 leakage, output capacitance and temperature
coefficients of the switching energies (see [Version 22 additions](#version-22-additions)), version 23 the
freewheeling device of the turn-on energy (see [Version 23 additions](#version-23-additions)) and version 24 resistors that heat the
thermal network in the schematic (see [Version 24 additions](#version-24-additions)).
The tables below describe the 1.x core (version 7) that every later version keeps. This document describes every field and its
unit, the compatibility promise and the migration chain from version 1. The implementation is
`crates/jouleon-io` (`ProjectDocument`, `Project`); the development history of each version is
in [`crates/jouleon-io/SCHEMA.md`](https://github.com/jouleon/jouleon-io/blob/main/SCHEMA.md).

## Compatibility promise

1. **Every Jouleon reads every older file.** Files of versions 1 to 22 open and are
   migrated in memory to the current version (chain below). Saving writes the current version.
2. **A newer file is refused with a clear error, never half-read.** A file whose
   `format_version` is above what this Jouleon supports gives the typed error
   `IoError::UnsupportedVersion(v)` (`IoError::is_newer_version()` is `true`) with the message
   "project format version v is newer than this Jouleon supports (up to 24); update Jouleon to
   open it". Version 0, a missing, negative or non-integer version is also an error.
3. **No silent data loss.** Unknown extra keys are ignored (so a file with a key added by a
   later 1.x release still opens), but a section that this reader would drop on the next save
   is an error: a `components` section in a file older than version 7, a `load_profile`, `optimizer` or
   `study.inductor.design` section in a file older than version 8, and
   `Project::from_json` of a file that embeds components (use `ProjectDocument::from_json`).
4. **Lossless and byte-stable.** Reading a file written by Jouleon and writing it again gives
   the same text, byte for byte (canonical writer: 2-space indentation, fixed key order,
   shortest round-trip number formatting, no trailing newline). Numbers must be finite; NaN
   and infinity cannot be written.
5. **Any change to the shape bumps the version** and adds a migration plus a stored golden
   file (`crates/jouleon-io/tests/golden/vN.jouleon`) that is loaded, migrated and evaluated
   in the tests.

## General rules

- The file is UTF-8 JSON, one object. Key order when written: `format_version`, `name`,
  `units`, `parts`, `thermal`, `study`, `simulation`, `components`.
- **Units:** SI everywhere (V, A, W, Ω, H, F, J, s, Hz, T, m, m², m³, K/W, J/K, S/m, Ω·m).
  Absolute temperatures in °C, temperature differences and coefficients in K or 1/K.
- **Strict about types, tolerant about extra keys:** wrong types, unknown `type` tags and
  unknown enum values are errors; unknown keys are ignored.
- **Structure is checked on load and save, physics on evaluation.** Loading checks finite
  numbers, unique and resolvable placement ids and the component rules below. Physical
  validity (e.g. `v_out < v_in`, R > 0) is checked by `jouleon-core` when the project is
  evaluated.
- **Optional keys** are written only when set (except where a default is stated).

## Top level

| Key | Type | Unit | Required | Meaning |
|-----|------|------|----------|---------|
| `format_version` | integer | – | yes | `16` (files of versions 1 to 15 are read and migrated) |
| `name` | string | – | yes | Display name |
| `units` | `"si"` | – | no (default `"si"`) | Unit system marker; only `"si"` exists |
| `parts` | array of placements | – | yes | Devices used by the study |
| `thermal` | object | – | yes | Thermal setup |
| `study` | object | – | yes | What is calculated |
| `simulation` | object | – | no (default analytic) | How it is calculated |
| `components` | object | – | no (absent = none) | Embedded component definitions |

## `parts`: placements

```jsonc
{ "id": "high_side", "library_id": "example-si-100v", "kind": "mosfet" }
```

| Key | Type | Meaning |
|-----|------|---------|
| `id` | string, not blank, unique in the project | Placement id used by `thermal` and `study` |
| `library_id` | string, not blank | Component id, resolved as described under [Component lookup](#component-lookup) |
| `kind` | `"mosfet"` \| `"igbt"` \| `"diode"` | Device class. A `diode` placement uses the antiparallel diode of an IGBT record |

## `thermal`

Exactly one of two variants (`type`).

**`per_device`**: every device has its own path from case to ambient.

| Key | Unit | Meaning |
|-----|------|---------|
| `t_ambient` | °C | Ambient temperature |
| `devices[].part` | – | Placement id (each at most once) |
| `devices[].r_case_ambient` | K/W | Case-to-ambient thermal resistance |
| `devices[].junction_case` | – | Optional junction-to-case model (below); absent = the component's Z_th,jc |

**`shared_heatsink`**: all listed devices sit on one heat sink.

| Key | Unit | Meaning |
|-----|------|---------|
| `t_ambient` | °C | Ambient temperature |
| `r_sink_ambient` | K/W | Heat sink to ambient |
| `devices[].part` | – | Placement id (each at most once) |
| `devices[].r_case_sink` | K/W | Case to sink (thermal interface) |
| `devices[].junction_case` | – | Optional, as above |

`junction_case`: `{ "type": "foster", "elements": [ { "r": K/W, "tau": s } ] }` or
`{ "type": "cauer", "elements": [ { "r": K/W, "c": J/K } ] }` (first Cauer stage at the
junction).

## `study`

One of eleven variants (`type`): the three templates below (`buck`, `half_bridge`, `b6`), the
seven converter templates of version 11 (`boost`, `dab`, `full_bridge`, `flyback`, `push_pull`,
`cllc`, `bidirectional_cll`, see [Version 11 additions](#version-11-additions-jouleon-23)) and
the own circuit `circuit` (version 9, [Version 9 and 10 additions](#version-9-and-10-additions-jouleon-21-and-22)).
Since version 11 every template study (the three below included) may also hold the optional
`schematic`.

**`buck`**: synchronous buck converter.

| Key | Unit | Meaning |
|-----|------|---------|
| `operating_point.v_in` | V | Input voltage |
| `operating_point.v_out` | V | Output voltage |
| `operating_point.i_out` | A | Output (inductor DC) current |
| `operating_point.i_ripple` | A | Peak-to-peak inductor ripple (optional if `l` is given) |
| `operating_point.l` | H | Output inductance; ΔI = (V_in − V_out)·D/(L·f_sw) in CCM (optional if `i_ripple` is given; with both they must agree within 1e-3 relative) |
| `operating_point.f_sw` | Hz | Switching frequency |
| `high_side`, `low_side` | – | Placement ids, kind `mosfet` |
| `inductor` | – | Optional output inductor (below); absent = ideal, not in the loss balance |

`inductor`:

| Key | Unit | Meaning |
|-----|------|---------|
| `l` | H | Optional, informational only (the ripple comes from `operating_point`) |
| `v_e` | m³ | Effective core volume |
| `a_e` | m² | Effective core cross-section |
| `turns` | – | Number of turns N ≥ 1 |
| `core` | – | `{ "type": "library", "material": "<id>" }` (built-in magnetic material, e.g. `example-ferrite`) or `{ "type": "steinmetz", "k", "alpha", "beta", "fit_range"? }` with k in W/m³ for f in Hz and B̂ in T; `fit_range` keys `f_min`, `f_max` (Hz), `b_peak_min`, `b_peak_max` (T), `t_min`, `t_max` (°C), each optional |
| `winding.r_dc_20` | Ω | DC resistance at 20 °C |
| `winding.alpha_t` | 1/K | Optional, default copper 0.00393 |
| `winding.ac_factor` | – | Optional F_R(f): `{ "type": "none" }` (default), `{ "type": "table", "frequencies": [Hz], "factors": [1] }`, `{ "type": "dowell", "layers", "thickness" (m), "porosity" (1), "rho_20" (Ω·m) }`, or `{ "type": "fem2d", "model": { "type": "foil_winding", "layers", "thickness" (m), "gap" (m), "width" (m), "sigma" (S/m), "mu_r" (1), "fineness" (1) }, "frequencies": [Hz], "refinement"? }` (re-computed on every evaluation) |
| `thermal.r_th` | K/W | Winding to reference |
| `thermal.reference` | – | `"ambient"` (default) or `"heatsink"` (the solved shared heat-sink temperature, analytic mode only) |

**`half_bridge`**: synchronous DC-DC half bridge (MOSFET leg).

| Key | Unit | Meaning |
|-----|------|---------|
| `operating_point.v_dc` | V | DC-rail voltage |
| `operating_point.v_out` | V | Output-side voltage, 0 < v_out < v_dc |
| `operating_point.i_l_avg` | A | Average inductor current, signed: positive from the switch node to the output (buck mode), negative into the leg (boost mode) |
| `operating_point.i_ripple` | A | Peak-to-peak ripple |
| `operating_point.f_sw` | Hz | Switching frequency |
| `high_side`, `low_side` | – | Placement ids, kind `mosfet` |

**`b6`**: three-phase two-level inverter, sine PWM.

| Key | Unit | Meaning |
|-----|------|---------|
| `operating_point.v_dc` | V | DC-link voltage |
| `operating_point.i_peak` | A | Phase current amplitude |
| `operating_point.m` | 1 | Modulation index |
| `operating_point.cos_phi` | 1 | Displacement power factor |
| `operating_point.f_sw` | Hz | Switching frequency |
| `igbts` | – | Six placement ids, kind `igbt`, order a upper, a lower, b upper, b lower, c upper, c lower |
| `diodes` | – | Six placement ids, kind `diode`, same order; all 12 ids distinct |

## `simulation`

| Key | Unit | Modes | Meaning |
|-----|------|-------|---------|
| `mode` | – | all | `"analytic"` (closed form), `"switching"` (brute-force periodic simulation) or `"shooting"` (Newton shooting); required inside the section |
| `t_stop` | s | switching | Time budget, at most floor(t_stop/T) periods |
| `rel_tol` | 1 | switching, shooting | Integration LTE tolerance (default 1e-4) |
| `max_periods` | – | switching | Period limit (default 100 000) |
| `ss_tol` | 1 | switching, shooting | Steady-state residual (default 1e-9) |
| `h_max` | s | switching, shooting | Largest step (default 1/(100·f_sw)) |
| `c_out` | F | all; buck, half bridge, boost, flyback | Template output capacitor (required in switching and shooting, no default; since version 15 also the analytic output ripple) |
| `c_out` | F | all; full bridge, push-pull | Output capacitor, optional: without it the core's nominal value for the operating point is used |
| `esr` | Ω | all; topologies with an output capacitor | Series resistance of the output capacitor (version 15, see below) |
| `f_out` | Hz | switching, shooting; B6 | Output frequency (required there, no default) |

`c_out` is not used by `dab`, `cllc` and `bidirectional_cll` (two stiff DC sides). The
switching and shooting modes of the transformer templates run with `ss_tol` and `loss_tol` set
per template when the project gives none (full bridge `ss_tol` 1e-7, `loss_tol` 1e-5;
push-pull `ss_tol` 1e-7, `loss_tol` 1e-4; CLLC and bidirectional CLL `ss_tol` 1e-7;
`PeriodicTemplate::recommended_options` of `jouleon-core`).

Options a mode does not use are kept and ignored.

## `components` (new in version 7)

The component definitions the project uses beyond the built-in library, for example parts
from the datasheet import. A project that embeds its imported parts is self-contained: it
opens and evaluates on any machine with the same results. The section has the record lists of
a Jouleon library file (`user_library.json`, library format version 2) without its
`format_version`:

```jsonc
"components": {
  "parts": [ /* MOSFET-like switches */ ],
  "igbts": [ /* IGBT switch positions with antiparallel diode */ ]
}
```

Both lists are optional on read; the writer writes both when the section is not empty and
omits the section when there are no components.

**`parts[]`** (MOSFET, GaN HEMT, SiC MOSFET; `jouleon_library::Switch`):

| Key | Unit | Meaning |
|-----|------|---------|
| `id` | – | Component id, not blank, unique across `parts` and `igbts` |
| `description` | – | Human readable, not blank |
| `technology` | – | e.g. `"Si MOSFET"`, `"SiC MOSFET"`, `"GaN HEMT"` |
| `v_ds_max` | V | Maximum drain-source voltage |
| `electrical.r_ds_on_25` | Ω | On-state resistance at 25 °C |
| `electrical.r_ds_on_tc` | 1/K | Linear temperature coefficient of R_DS(on) |
| `electrical.e_on_ref`, `electrical.e_off_ref` | J | Turn-on / turn-off energy at the reference point and 25 °C. A turn-on energy that the datasheet measured with a body diode contains the recovery of that diode |
| `electrical.freewheel` | – | Optional, since library format 6: freewheeling device of the turn-on test and recovery of the part, see [Version 23 additions](#version-23-additions) |
| `electrical.e_on_tc`, `electrical.e_off_tc` | 1/K | Relative temperature coefficients of the energies above 25 °C, optional (0), since library format 5 |
| `electrical.i_ref` | A | Reference current of the energies |
| `electrical.v_ref` | V | Reference voltage of the energies |
| `z_th_jc.elements[]` | – | Junction-to-case Foster network, `r` in K/W, `tau` in s |
| `source` | – | Provenance (below), required |

**`igbts[]`** (`jouleon_library::IgbtRecord`):

| Key | Unit | Meaning |
|-----|------|---------|
| `id`, `description`, `technology` | – | As above |
| `package` | – | `"discrete"` or `"module"` (one switch position of a module) |
| `v_ces_max` | V | Collector-emitter blocking voltage |
| `i_c_nom` | A | Nominal collector current per position |
| `igbt.on_state`, `diode.on_state` | – | Linearised characteristic: `t_j_ref` (°C), `v_0_ref` (V), `v_0_tc` (V/K, absolute), `r_ref` (Ω), `r_tc` (1/K, relative) |
| `igbt.switching` | – | Optional: `e_on_ref`, `e_off_ref` (J) and `scaling` |
| `diode.recovery` | – | Optional: `e_rec_ref` (J) and `scaling` |
| `diode.recovery_free` | – | Optional (`false`), since library format 6: `true` for a diode without reverse recovery (SiC Schottky) |
| `scaling` | – | Test point `i_ref` (A), `v_ref` (V), `t_j_ref` (°C) and exponents `k_i`, `k_v` (1), `tc_e` (1/K) |
| `igbt.e_on_table`, `igbt.e_off_table`, `diode.e_rec_table` | – | Optional sampled curves: `currents` (A), `voltages` (V), `temperatures` (°C), `energies` (J; current varies fastest, then voltage, then temperature) |
| `igbt.r_g_on`, `igbt.r_g_off` | Ω | Optional gate resistances of the energy test |
| `igbt.z_th_jc`, `diode.z_th_jc` | – | Foster networks, `r` in K/W, `tau` in s |
| `source` | – | Provenance (below), required |

**`source`** of every record:

- `{ "kind": "datasheet", "title", "manufacturer", "document_number"?, "revision", "page",
  "url"?, "extracted_by": { "method": "manual", "by"? } | { "method": "ai_import",
  "reviewer" } }`: values from a manufacturer datasheet; all named text fields not blank.
- `{ "kind": "example", "note"? }`: generic example part with illustrative values. Only for
  ids starting with `example-`, whose description contains "example". An `example-*` id may
  not claim a datasheet.

Missing data stays absent; Jouleon never fills a value in for a real part number.

### Component lookup

A placement's `library_id` is looked up **first in the project's `components`, then in the
built-in library** (`jouleon_io::resolve_component`). A component id that is also the id of a
built-in example part (`example-*`) is a validation error ("id … is already used by a part of the
built-in library"). The part number of a real built-in part (since 3.9, e.g. `G3R40MT12K`) is allowed:
the project may have been stored with its own record before the library got that part, and the
project's record counts. An id that neither knows is an error when the project is evaluated. Magnetic core
materials (`inductor.core.material`) are resolved in the built-in library only.

## Version 8 additions (Jouleon 2.x)

All three are optional and written only when present, after `simulation` and before
`components`. Field-by-field description with units: [`crates/jouleon-io/SCHEMA.md`](https://github.com/jouleon/jouleon-io/blob/main/SCHEMA.md#version-8-jouleon-20).

- **`load_profile`** (simulation mode 4): channels named after project parameters
  (`load_current` A, `switching_frequency` Hz, `ambient_temperature` °C, …), strictly increasing
  `time` in s, one row of SI values per time, `step` or `linear` interpolation, repeat count,
  optional step limit `h_max` (s) and heat-sink capacity `c_sink` (J/K). CSV import/export with
  the header `time [s];load_current [A];…`.
- **`optimizer`**: parameters with bounds, objective (`total_loss`, `efficiency`,
  `max_junction_temperature`), optional constraints `t_j_max` (°C) and `b_peak_max` (T), method
  and tolerances.
- **`study.inductor.design`**: magnetics designer inputs (library core id, air gap in m,
  fringing on/off, conductor round/foil/litz in m, layers, porosity, ρ20 in Ω·m, μ_r, B_sat(T)).

Schematics drawn in the app can also be saved as separate `*.jsch.json` files (own
`format_version` 1, `jouleon_io::schematic`); since version 9 a project can embed one as its
study (next section).

## Version 9 and 10 additions (Jouleon 2.1 and 2.2)

Field-by-field description with units and examples: [`crates/jouleon-io/SCHEMA.md`](https://github.com/jouleon/jouleon-io/blob/main/SCHEMA.md#version-10-current-jouleon-22).

- **Version 9: `study.type = "circuit"`** (own circuit). `study.schematic` holds the data of a
  `*.jsch.json` file without its own version; the optional `study.analysis` sets the mode
  (`transient`, `periodic_shooting`, `periodic_brute_force`), `t_stop` (s), `h_max` (s),
  `period` (s) and `dc_start`.
- **Version 10: parts, thermal coupling and sweep for the circuit study.** A diode, MOSFET or
  IGBT symbol may name an entry of `parts` (`symbol.part`); such parts need a `thermal.devices`
  entry. Optional `study.junction_temperature` (°C) fixes T_j for every part; without it the
  junction temperatures come from the electro-thermal fixed point. Optional `study.sweep`
  (`symbol`, `parameter`, 1 to 200 `values` in the parameter's SI unit) runs the study once per
  value.

## Version 11 additions (Jouleon 2.3)

Field-by-field history: [`crates/jouleon-io/SCHEMA.md`](https://github.com/jouleon/jouleon-io/blob/main/SCHEMA.md#version-11-jouleon-23).
The authoritative list of every template's fields (key, SI unit, valid range, default, part
roles, simulation modes, label keys) is the template registry `jouleon_io::registry`
(`templates()`); the table below is its state in Jouleon 2.3.0. Physical validity (the ranges
in the last column) is checked by `jouleon-core` when the study is evaluated, not on load.

**New study types.** Each has an `operating_point` object (SI numbers, required unless noted)
and its part roles (placement ids of `parts`; a role with positions is a JSON array in the
order given). `n` is always the turns ratio **n = N_p/N_s** (primary over secondary turns), in
every template. A full bridge lists leg a upper, leg a lower, leg b upper, leg b lower; the
secondary bridge of a `dab`, `cllc` or `bidirectional_cll` has the same order.

| `study.type` | `operating_point` keys (unit) | Part roles (kind) | Validity (core) |
|---|---|---|---|
| `boost` | `v_in`, `v_out` (V), `i_out`, `i_ripple` (A, peak to peak, 0 = no ripple), `f_sw` (Hz) | `high_side` (`mosfet` = synchronous, or `diode`), `low_side` (`mosfet`) | `v_out` > `v_in`; with a diode rectifier the converter enters DCM when the valley current would be negative |
| `dab` (dual active bridge, single phase shift) | `v_in`, `v_out` (V), `n` (1), `l_s` (H, referred to the primary), `phase_shift` (rad), `f_sw` (Hz) | `primary`: 4, `secondary`: 4 (`mosfet`) | −π/2 ≤ `phase_shift` ≤ π/2; > 0: power from primary to secondary, < 0 back |
| `full_bridge` (isolated phase-shifted full bridge) | `v_in`, `v_out` (V), `i_out` (A), `n` (1), `l_lk` (H, referred to the primary), `i_ripple` (A, output inductor, peak to peak), `f_sw` (Hz); optional `c_oss` (F, energy-equivalent output capacitance per primary switch, default 0, written only when not 0) | `primary`: 4 (`mosfet`), `rectifier`: 4 (`diode` or `mosfet`) | `n`·`v_out` < `v_in`; output inductor in CCM (`i_out` ≥ `i_ripple`/2) |
| `flyback` | `v_in`, `v_out` (V), `i_out` (A), `n` (1), `l_m`, `l_lk` (H, referred to the primary), `v_clamp` (V, RCD clamp), `f_sw` (Hz), optional `c_oss` (F) | `switch` (`mosfet`), `rectifier` (`diode` or `mosfet`) | `v_clamp` > `n`·`v_out`; CCM or DCM follows from `l_m`; `l_lk` = 0: no clamp loss; modes 2 and 3 need `l_lk` > 0 |
| `push_pull` | `v_in`, `v_out` (V), `i_out` (A), `n` (1, one primary half winding to one secondary half winding), `i_ripple` (A, output inductor, peak to peak), `f_sw` (Hz, of each switch) | `switches`: 2 (positions a, b; `mosfet`), `rectifier`: 2 (positions a, b; `diode` or `mosfet`) | `v_out` < `v_in`/`n` (duty < ½); output inductor in CCM |
| `cllc` (symmetric bidirectional CLLC) | `v_in`, `v_out` (V), `n` (1), `l_r1` (H), `c_r1` (F), `l_r2` (H), `c_r2` (F, both on the secondary side, not referred), `l_m` (H, referred to the primary), `f_sw` (Hz), optional `direction` (`forward`, the default, omitted when written; `reverse`: the secondary bridge drives) | `primary`: 4, `secondary`: 4 (`mosfet`) | all values > 0 |
| `bidirectional_cll` (C_s–L_s series tank, L_p magnetizing; Hillers, Christen, Biela, EPE-PEMC 2012) | `v_in`, `v_out` (V), `n` (1), `c_s` (F), `l_s` (H), `l_p` (H, referred to the primary), `f_sw` (Hz), optional `direction` as for `cllc` | `primary`: 4, `secondary`: 4 (`mosfet`, secondary rectifies synchronously) | all values > 0 |

All seven studies are calculated in all simulation modes (`registry.implemented`). Mode 1 of the
resonant templates (`cllc`, `bidirectional_cll`) is the exact steady state of the circuit with the
on-resistances (up to v3.17 the first-harmonic approximation); modes 2 and 3 simulate the circuit. For the resonant templates both DC sides are fixed and
`f_sw` sets the transferred power (frequency control). Template-specific limits of the models
are in the [release notes](releases/v2.3.0.md#known-limitations).

**Stored schematic.** Every template study (`buck`, `half_bridge`, `b6` and the seven new
ones) may hold `study.schematic`: the data of a `*.jsch.json` file without its own version,
the schematic shown read-only for the template project and the start of "edit as own circuit".
It is data only: the study is calculated from its operating point, never from the schematic.
`jouleon_io::schematic::templates` lays it out from the study (fixed hand-placed layouts); the
app and `Project::refresh_template_schematic` rewrite it when the operating point, the parts
or `simulation.c_out` / `f_out` change. A symbol `part` in it must name an entry of `parts`,
at most once. A file without `schematic` is valid; the app then lays one out when it opens
the project.

**Project parameters** (sweeps, optimizer, load profiles; `ProjectParameter`): the existing
ones apply to the new studies (`load_current` = `i_out`, `switching_frequency`, `input_voltage`
= `v_in`, `output_voltage` = `v_out`, `ripple_current`, `ambient_temperature`), plus the new
`phase_shift` (rad, DAB), `turns_ratio` (1, `n` of every isolated template),
`series_inductance` (H: DAB `l_s`, full bridge and flyback `l_lk`, CLLC `l_r1`, CLL `l_s`),
`magnetizing_inductance` (H: flyback and CLLC `l_m`, CLL `l_p`) and `resonant_capacitance` (F:
CLLC `c_r1`, CLL `c_s`). The fields `flyback.v_clamp`, `cllc.l_r2` and `cllc.c_r2` have no
parameter; the power `direction` is an enum and cannot be swept.

## Version 12 additions (Jouleon 2.10)

Field-by-field history: [`crates/jouleon-io/SCHEMA.md`](https://github.com/jouleon/jouleon-io/blob/main/SCHEMA.md#version-12-current-jouleon-210).
Every key is optional; a file of version 1 to 11 that uses one is an error.

| Key | Type / unit | Meaning |
|---|---|---|
| `transformer` | object | Multi-winding transformer on a library core and material (`jouleon_core::losses::TransformerDesign`): `core`, `material` (library ids), `gap` (m), `fringing`, `windings` (turns, conductor in m, `rho_20` in Ω·m, `alpha_t` in 1/K, signed `current_ratio` I_k/I_1, winding 0 = primary), `sections` (build from the core outwards: `winding`, `turns`, `layers`, `insulation` in m), `excitation` (`sine`: `f` Hz, `v_rms` V, `i_rms` A; `rectangular`: `f` Hz, `v` V, `i` A, `duty` 1), `overrides` (`ac_factor`: one F_R table or null per winding, `l_leak` H, e.g. from a 2D field), optional `t_ambient` (°C), `steinmetz_t` |
| `load_profile.rainflow_hysteresis` | K | Rainflow hysteresis gate: reversals smaller than this are filtered before counting |
| `load_profile.lifetime` | object | Lifetime model for the semiconductors: `{"model": "lesit", "a", "alpha", "e_a" (J)}` or `{"model": "bayerer", "t_on" (s), "i_bond" (A), "v_block" (V), "d_bond" (m)}`; Miner damage, repetitions and life per device |
| `study.inductor.core.steinmetz_t`, `study.inductor.design.steinmetz_t` | `{ct0, ct1 (1/K), ct2 (1/K²)}` | Core-loss temperature factor c_T = ct0 − ct1·T + ct2·T² (T in °C) |
| `study.inductor.design.mu_bias` | object | Permeability roll-off: `{"type": "rolloff", "h_half" (A/m), "exponent"}` or `{"type": "table", "h" (A/m), "ratio"}` |
| `study.inductor.thermal.c_th` | J/K | Heat capacity of the inductor; the mission then treats it as a one-node RC model |

## Version 13 additions (Jouleon 2.11)

One optional top-level section; a file of version 1 to 12 that uses it is an error.

| Key | Type / unit | Meaning |
|---|---|---|
| `sweep.axes` | array, 1 to 3 | Each axis: `target` and `range`. Evaluated on the full grid, row-major (last axis fastest), at most 1 000 000 points |
| `sweep.axes[].target` | object | `{"project": "<parameter>"}` (a project parameter as in `optimizer.parameters`, its SI unit) or `{"circuit": {"symbol": "R1", "parameter": "r"}}` (own circuit: a symbol key in its SI unit; empty `symbol` with `t_ambient` or `t_j` in °C) |
| `sweep.axes[].range` | object | `{"grid": {"lower", "upper", "points", "spacing": "linear" \| "log"}}` (target's unit) or `{"values": [ … ]}` (explicit values, run in this order) |
| `sweep.outputs` | array of strings | Optional: the output keys selected for display (`total_loss`, `efficiency`, `p_out`, `t_j_max`, `loss:<device>`, `t_j:<device>`, `t:<resistor>`, …); does not change what is computed |

The format-12 own-circuit `study.sweep` (`symbol`, `parameter`, `values`) moved here: it is read
as a `sweep` with one `values` axis.

The `cllc` and `bidirectional_cll` studies take two optional keys (default 0, written only when
not 0): `c_oss` (F, charge-equivalent output capacitance per switch of the driving bridge) and
`t_dead` (s, dead time of the driving bridge). With both > 0 the analytic mode adds the ZVS
transition (residual voltage and turn-on loss C_oss·V_r²); `t_dead` < 1/(2·`f_sw`). Modes 2/3
of a project do not use them yet (no body-diode model of the project devices).

## Version 14 additions (Jouleon 3.6)

One optional object in the `analysis` of an own-circuit study: a digital controller as a script,
which closes the control loop of a transient run. A file of version 1 to 13 that has it is an error.

| Key of `study.analysis.controller` | Type / unit | Meaning |
|---|---|---|
| `enabled` | boolean, default `true` | `false`: the circuit runs open loop, the controller is kept |
| `t_sample` | s, optional | Sampling period; absent: the PWM period of the first gate |
| `t_offset` | s, default 0 | Time of the first sample |
| `t_delay` | s, optional | Computation delay from the sample until the duty cycle can act; absent: one sampling period |
| `inputs[]` | `{"name", "signal"}` | Measured values: `v(net)` and `v(net, net)` in V, `i(element)` in A |
| `outputs[]` | `{"name", "gates": [ … ], "initial"}` | Duty cycles (0 to 1) and the switch symbols that follow them; `initial` acts until the first result does (absent: the duty cycle drawn at the switch) |
| `parameters[]` | `{"name", "value"}` | Numbers of the script, `p.<name>` |
| `script` | array of strings (lines) or one string | [Rhai](https://rhai.rs/book/) source with `control(m, p)` and optionally `init(p)` |

At every sample `control` gets the measured values `m` (and `m.t` in s) and the parameters `p` (and
`p.t_s`, the sampling period in s), keeps its state in `this`, and returns the duty cycles. A duty
cycle acts from the first start of a PWM period after the delay on. The script has no access to
files, network or clock, and its operations per sample, the size of its values and the data it keeps
are limited, because a project file can come from anywhere. It is checked when the
circuit runs, not when the file opens, so an unfinished script can be stored. Example:
[`examples/projects/controlled-buck.jouleon`](../examples/projects/controlled-buck.jouleon).

## Version 15 additions

Two optional inputs. A file of version 1 to 14 that has one of them (for the inductor: outside the
buck study) is an error.

| Key | Type / unit | Meaning |
|---|---|---|
| `study.inductor` | object | Filter inductor of the studies `half_bridge`, `boost`, `full_bridge` and `push_pull`, with the same keys as in the buck study, `design` included. Its loss counts in the total loss, the efficiency and the load profile. These four studies need `i_ripple` > 0 with an inductor. `flyback`, `b6`, `dab`, `cllc` and `bidirectional_cll` have no plain filter inductor |
| `simulation.esr` | Ω, ≥ 0 | Series resistance of the output capacitor (buck, half bridge, boost, full bridge, flyback, push-pull), constant over frequency and temperature. Its loss ESR·I_rms² counts in the total loss and the efficiency in every mode, its voltage in the output ripple. The simulated circuit and the stored schematic have no ESR, and the load profile does not include the loss |

## Version 16 additions

Inputs of the EMC analysis (conducted emission) of an own circuit, all optional. A file of version 1
to 15 that has one of them is an error.

| Key | Type / unit | Meaning |
|---|---|---|
| Symbol kind `lisn` | pins `supply_1`, `supply_2`, `out_1`, `out_2`, `pe` | Artificial network between the supply and the converter. `params`: `l` (H, inductance of each line), `c_supply` (F, each line to the reference on the supply side), `c_couple` (F, coupling capacitor to the receiver), `r_measure` (Ω, 50 Ω of the receiver), `r_bleed` (Ω, discharges the capacitor on the supply side) |
| `symbol.parasitics` | object | Parasitic values of the part, which act in the EMC analysis only: `esr` (Ω) and `esl` (H) of a capacitor, `c_par` (F, winding) of an inductor, `c_case` (F, to the heat sink) of a switch, diode, MOSFET or IGBT |
| `study.analysis.emc.limits` | array of ids | Built-in limits to compare with, e.g. `cispr11-group1-class-a` |
| `study.analysis.emc.own_limits` | array of limit records | Limits of the user: `id`, `name`, `quasi_peak` and `average` (at least one; `{"points": [{"f", "level"}, …]}`, corners in Hz and dBµV, straight over the logarithm of the frequency), optional `network_l` (H, inductance of the artificial network the limit is for), `note` and `source` |
| `study.analysis.emc.edges` | object, optional | Real switching edges; absent: ideal switches. `t_dead` (s, extra delay of every turn-on, for a bridge drawn without dead time), `t_j` (°C), `l_stray` (H, stray inductance in the drain lead of every MOSFET), `drive` (gate voltages in V, gate resistors in Ω, edge of the driver in s), `device` (MOSFET for every switch), `devices` (MOSFETs of single switches) |
| `study.analysis.emc.settle_periods` | integer, 1 to 50, default 2 | Periods calculated before the evaluated one |

The disturbance voltages themselves are never stored: a project file holds inputs only. Example:
[`examples/projects/emc-half-bridge.jouleon`](../examples/projects/emc-half-bridge.jouleon).

## Version 17 additions

Inputs of the EMC filter design of an own circuit, all optional. A file of version 1 to 16 that has
one of them is an error.

| Key | Type / unit | Meaning |
|---|---|---|
| Symbol kind `cm_choke` | pins `a1`, `b1` (line 1), `a2`, `b2` (line 2); the dots are at `a1` and `a2` | Common-mode choke. `params`: `l_m` (H, magnetising inductance of one winding), `l_leak` (H, stray inductance of each winding), `r` (Ω, each winding), optional `permeability` (table of `f` in Hz, `mu_re` and `mu_im`: complex relative permeability; used by the frequency response and by the EMC analysis) and `core` (`turns`, `a_e` in m², `b_sat` in T: for the flux density) |
| `symbol.parasitics`, more keys | object | `r_par` (Ω, parallel loss resistance) of an inductor, `c_par` (F, each winding) of a common-mode choke, `c_winding` (F, winding 1 to every other winding) of a transformer. As in version 16 they act in the EMC analysis only |
| `study.analysis.passives[]` | array | Losses of passive parts of the circuit, one entry per `symbol`, by `type`: `choke` (optional `winding`, `r_th` in K/W to the ambient), `inductor` (`v_e` in m³, `a_e` in m², `turns`, `core`, `winding`, `thermal`: as `study.inductor`) and `capacitor` (`esr` in Ω, `r_th` in K/W). Their losses are listed in the result and do not act back on the circuit; the EMC analysis adds them to the losses of the semiconductors |
| `study.analysis.emc.edges`, more keys | object | `igbt` (IGBT for every IGBT symbol) and `igbts` (IGBTs of single symbols): real edges with tail current; `r_th` (K/W, junction to ambient: `t_j` follows from the losses). `device` may be absent in a circuit with IGBTs only |
| `study.analysis.emc.filter` | object | Frequency response of the filter: `converter` (names of the nets of line 1 and line 2 on the converter side), `parts` (names of the parts of the filter; empty: all between the artificial network and the converter), `terminations` (`source_cm`, `load_cm`, `source_dm`, `load_dm`: series `r` in Ω, `l` in H and optional `c` in F; default 50 Ω) and `supply` (impedance of the supply for the output impedance, default 0 Ω) |

Example: [`examples/projects/emc-half-bridge-filter.jouleon`](../examples/projects/emc-half-bridge-filter.jouleon).

## Version 18 additions

Inputs of the estimate of the radiated emission, optional. A file of version 1 to 17 that has them is an
error. The estimate needs no schematic of the EMC setup: it starts from a given current.

| Key | Type / unit | Meaning |
|---|---|---|
| `study.analysis.emc.radiated.sources[]` | array, at most 8 | Cables and loops, each calculated for itself: unique `name` and `type` (`cable` or `loop`) |
| … of a `cable` | object | `length` (m, 0.01 to 10), optional `height` (m above the floor or the plane), `route` (`horizontal` or `down`, on a test site) and `far_end` (`low`, `open` or `matched`). What is absent is not known: every case is calculated and the result is a band |
| … of a `loop` | object | `area` (m²), optional `height` (m) |
| `sources[].current` | object, optional | `f` (Hz, ascending) and `level` (dBµA, RMS; cable: total common-mode current of all conductors, the largest along the cable), `detector` (`peak`, `quasi_peak` or `average`; default `peak`). Absent: only the allowed current is calculated |
| `study.analysis.emc.radiated.setups[]` | array, at most 6 | `distance` of the antenna (m) and `site` (`bench` or `test_site`); default: 1 m on a bench, 3 m and 10 m on a test site |
| `study.analysis.emc.radiated.limits` | array of ids | Built-in limits, e.g. `un-r10-component-1m`; each is compared only at its own distance |
| `study.analysis.emc.radiated.own_limits` | array of limit records | As `emc.own_limits`, with levels in dBµV/m and the `setup` that the limit belongs to |

## Version 19 additions

A current from the schematic for the estimate of the radiated emission, optional. A file of version 1 to 18
that has it is an error.

| Key | Type / unit | Meaning |
|---|---|---|
| `study.analysis.emc.radiated.sources[].circuit` | object, optional | Calculates the current from the circuit instead of `current`; only one of the two can be given. `from`: `supply_cable` (common-mode current of the cable between the artificial network and the converter; for one source of type `cable`, whose `far_end` is absent or `low`) or `element` (current of the part `element`, for a `loop`). Needs an artificial network and `study.analysis.emc.edges` |

## Version 20 additions

Non-linear inductors and capacitors, a thermal network in the schematic, junction temperatures over time and the
load profile of an own circuit.
Everything in it is optional. A file of version 1 to 19 that has one of these inputs is `IoError::Invalid`
("… added in version 20; set format_version to 20 to keep it"). Migration of a version-19 file: nothing but
the version.

**Inductor that saturates, capacitor that depends on the voltage** (jouleon/jouleon#423, #424): `saturation` in
the `params` of an inductor symbol, `bias` in those of a capacitor. The drawn `l` or `c` stays the nominal
value; the simulation follows the characteristic.

```jsonc
{ "kind": "inductor", "params": { "l": 1e-5, "i0": 0, "saturation": <one of> } }
{ "type": "soft_knee", "i_sat": 20, "drop": 0.2, "l_min": 2e-6 }   // data sheet: A, 1, H
{ "type": "incremental", "i": [0, 10, 20], "l": [1e-5, 9e-6, 7e-6] } // dψ/di in H over A
{ "type": "apparent", "i": [5, 10, 20], "l": [1e-5, 9.8e-6, 9e-6] }  // ψ/i in H, e.g. of the 2D field
{ "type": "flux", "i": [0, 10, 20], "psi": [0, 1e-4, 1.8e-4] }       // Wb over A
{ "type": "core", "turns": 20, "i_max": 50,                          // core, turns and gap
  "path": { "a_e": 1e-4, "l_e": 0.06, "mu_r": 2000, "l_g": 5e-4, "fringing_window": null }, // m², m, 1, m, m
  "bias": { … } }                                                    // permeability over the field strength

{ "kind": "capacitor", "params": { "c": 2.2e-5, "v0": 0, "bias": <one of> } }
{ "type": "derating", "v": [0, 6, 12, 25], "ratio": [1, 0.8, 0.5, 0.2] } // C(V)/c over V
{ "type": "incremental", "v": [0, 400], "c": [2e-9, 1e-10] }             // dq/dv in F
{ "type": "charge", "v": [0, 10], "q": [0, 1e-4] }                       // C over V
```

**Thermal network in the schematic** (jouleon/jouleon#422): six symbol kinds on nets of their own. A
semiconductor without `device_heat` keeps its entry in `thermal`.

```jsonc
{ "kind": "thermal_resistor",  "params": { "r_th": 0.5 } }     // K/W
{ "kind": "thermal_capacitor", "params": { "c_th": 200 } }     // J/K
{ "kind": "heat_source",       "params": { "p": 5 } }          // W
{ "kind": "fixed_temperature", "params": { "t": 60 } }         // °C
{ "kind": "thermal_ambient" }                                  // thermal.t_ambient
{ "kind": "device_heat", "params": { "device": "Q1", "at": "case" } }  // or "junction"
```

Since v3.17.4 `heat_source` and `thermal_capacitor` have a second pin `ref`, two grid steps below the part
(before rotation), that closes the circuit. The keys are the same: an open `ref` counts as connected to
ambient, so older files give the same result, with a warning, unless a thermal wire or pin already lies on the
place of the new pin. A heat source takes its heat from the net at
`ref`; the `ref` of a heat capacity belongs to ambient or a fixed temperature. A network without
`device_heat` runs alone or next to a circuit; if no part comes from the library, a transient gives its
temperatures over time also without `junction_over_time`, of which only `start` counts then.

**Junction temperatures over time** (jouleon/jouleon#421): `study.analysis.junction_over_time` of a transient.

```jsonc
"junction_over_time": {
  "start": { "type": "ambient" },          // default; or "steady_state"; or "temperature" with "t" in °C
  "update_interval": 1e-4,                 // s; absent: one period of the highest switching frequency
  "c_sink": 200 }                          // J/K, shared heat sink of the thermal setup; absent: 0
```

**Load profile of an own circuit** (jouleon/jouleon#421): `load_profile.circuit_channels`, the parameters of
symbols in the columns after `channels`. Of the project parameters only `ambient_temperature` is allowed.

```jsonc
"load_profile": {
  "channels": ["ambient_temperature"],
  "circuit_channels": [ { "symbol": "Iload", "parameter": "value" } ],
  "time": [0, 10, 20], "values": [[25, 50], [25, 10], [25, 10]] }   // s; °C, A
```

## Version 21 additions

Version 21 is version 20 plus outputs of the controller for more than duty cycles, the thyristor and the
frequency response of an own circuit. Everything in it is optional. A file of version 1 to 20 that has one of
these inputs is `IoError::Invalid` ("… added in version 21; set format_version to 21 to keep it"). Migration of
a version-20 file: nothing but the version.

**Controller** (jouleon/jouleon#425): `kind` of an output, `comparators` that call the script between the
samples, their delay, and the signal `t(<symbol>)`.

```jsonc
"controller": {
  "inputs": [ { "name": "t_j", "signal": "t(Q1)" } ],       // °C, needs a library part and junction_over_time
  "outputs": [
    { "name": "duty", "gates": ["Q1", "Q2"] },                // no kind: duty cycle
    { "name": "f", "kind": { "type": "frequency", "min": 1e5, "max": 2.5e5 }, "gates": ["Q1", "Q2"] },  // Hz
    { "name": "ph", "kind": { "type": "phase", "min": 0, "max": 0.25 }, "gates": ["Q3", "Q4"] },  // periods
    { "name": "on", "kind": { "type": "state" }, "gates": ["Q1", "Q2"] },   // 1 on, 0 off
    { "name": "i_max", "kind": { "type": "level" }, "gates": [] } ],        // threshold, unit of the signal
  "comparators": [
    { "name": "upper", "signal": "i(L1)", "level": "i_max",   // name of a level, or a number
      "slope": -1e5,                                          // per s from each sample on; absent: 0
      "edge": "rising" } ],                                   // or "falling", "both"
  "t_comparator": 5e-8 }                                      // s until the result acts; absent: 0
```

A phase shift is added to the drawn phase, at a thyristor to the drawn firing angle: Δα/2π.

**Thyristor** (jouleon/jouleon#426), pins `anode` and `cathode`; library parts: `find_thyristor` of
`jouleon-library`.

```jsonc
{ "kind": "thyristor", "params": {
    "r_on": 0.006, "r_off": 1e6, "v_t0": 0.85,                // Ω, Ω, V
    "t_q": 1.5e-4,                                            // s; 0: no check of the turn-off time
    "firing": { "f_line": 50, "natural": 0,                   // Hz; rad, natural commutation point
                "alpha": 0.785, "width": 2.09,                // rad, firing angle and pulse width
                "follows": "T1" } } }                         // f_line, alpha and width of T1; absent: its own
```

**Frequency response** (jouleon/jouleon#427): `study.analysis.frequency_response`.

```jsonc
"frequency_response": { "f_min": 100, "f_max": 1e5, "points": 100,   // Hz
  "quantity": <one of> }
{ "type": "response", "input": <signal>, "outputs": ["v(out)", "i(L1)"] }
{ "type": "input_impedance", "source": "V1" }
{ "type": "output_impedance", "at": "v(out)" }
{ "type": "loop_gain", "output": "duty", "amplitude": 0.002, "t_settle": 1e-3 } // unit of the output, s
// <signal>
{ "type": "source", "symbol": "V1" }
{ "type": "duty", "gates": ["Q1", "Q2"],                     // also "phase"
  "sampling": "natural" }                                    // absent: "natural"; or "period_start"
{ "type": "frequency", "gates": ["Q1", "Q2"] }
```

## Version 22 additions

Optional keys. A file of version 1 to 21 that has one of them is `IoError::Invalid`
("… added in version 22; set format_version to 22 to keep it"). Migration of a version-21 file: nothing but the
version.

| Key | Type / unit | Meaning |
|---|---|---|
| `study.operating_point.l_lk` (`push_pull`) | H, > 0, optional | Total leakage inductance referred to one primary half. It lowers the turn-on energy of the switches and sets the loss of the drain clamps in every simulation mode. Without the key: 10⁻³·n²·L_out with L_out from the current ripple, at most 10⁻³·V_in·n/(I_out·f_sw) |
| `study.operating_point.c_oss` (`flyback`) | F, ≥ 0, optional | Energy-equivalent output capacitance of the switch and any external capacitance across it. Its energy that `e_off_ref` does not contain is lost at every turn-on. Without the key: 0, no such loss |
| `components.parts[].electrical.e_on_tc`, `e_off_tc` | 1/K, optional | Relative change of the turn-on and turn-off energy per kelvin of junction temperature above 25 °C. Without the key: 0. Also in library files since format 5 |

## Version 23 additions

Optional keys of embedded components, also in library files since format 6. A file of version 1 to 22 that has one of
them is `IoError::Invalid`. Migration of a version-22 file: nothing but the version. Without the keys every loss is
the same as before.

| Key | Type / unit | Meaning |
|---|---|---|
| `components.parts[].electrical.freewheel.e_on_diode` | `"with_recovery"` \| `"without_recovery"`, optional | Freewheeling device of the test that gave `e_on_ref`: a body diode or another pn diode, or a SiC Schottky diode or GaN HEMT. Without the key: not stated |
| `components.parts[].electrical.freewheel.e_on_other` | `{ "e_ref": J ≥ 0, "tc": 1/K }`, optional | Turn-on energy at the same current and voltage with the other kind of device, `tc` (optional, 0) as `e_on_tc`. Without `tc` this energy stays at its 25 °C value, even if `e_on_tc` is given. Needs `e_on_diode` |
| `components.parts[].electrical.freewheel.recovery_free` | bool, optional | `true`: the part conducts in reverse without a stored charge (GaN HEMT) |
| `components.igbts[].diode.recovery_free` | bool, optional | `true`: the diode has no reverse recovery (SiC Schottky); it must not have `recovery` data then |

Each hard turn-on counts the energy that was measured with the kind of device the converter has. If only the other
energy is known, it counts unchanged and the result has a warning with the direction.

## Version 24 additions

A resistor as heat source of the thermal network in the schematic (jouleon/jouleon#474). A file of version 1 to 23 that has one of
these values is `IoError::Invalid` ("… added in version 24; set format_version to 24 to keep it"). Migration of a version-23 file:
nothing but the version.

```jsonc
{ "name": "R1", "kind": "resistor", "params": { "r": 10,   // Ω at t_ref
  "tc": 0.004,                                             // 1/K, R = r·(1 + tc·(T − t_ref)); absent: 0, constant
  "t_ref": 25 } }                                          // °C; absent: 25
{ "name": "H1", "kind": "device_heat", "params": { "device": "R1" } }   // before version 24 only a semiconductor
```

The net of the `device_heat` of a resistor is its body; `at` has no effect there. Without such a symbol the resistance stays `r`.
The EMC analysis uses `r` too, the frequency response R(T) of the operating point. A fixed `study.junction_temperature` also holds for
these resistors when a semiconductor has a library part; without one it has no effect.

## Migration chain

Each step is applied in memory when an older file is opened; the file on disk is only changed
when the user saves.

| From → to | Change |
|-----------|--------|
| 1 → 2 | `study.high_side` / `low_side` library ids become placements `high_side` / `low_side` of kind `mosfet`; `t_ambient` and `r_th_case_ambient` become a `per_device` thermal setup; `units` = `"si"` |
| 2 → 3 | Only the version (version 3 adds the `half_bridge` and `b6` studies) |
| 3 → 4 | `simulation` = `{ "mode": "analytic" }` |
| 4 → 5 | `simulation` belongs to the project; a buck study gets no inductor (version 5 adds `study.inductor`) |
| 5 → 6 | Only the version (version 6 adds `operating_point.l` and `core.fit_range`); a version-5 buck point must have `i_ripple` and no `l` |
| 6 → 7 | Only the version; no components (version 7 adds `components`) |
| 7 → 8 | Only the version (version 8 adds `load_profile`, `optimizer` and `study.inductor.design`) |
| 8 → 9 | Only the version (version 9 adds the `circuit` study) |
| 9 → 10 | Only the version (version 10 adds `symbol.part`, `study.junction_temperature` and `study.sweep`); a file of version 1 to 9 that uses one of these keys is an error |
| 10 → 11 | Only the version (version 11 adds the `boost`, `dab`, `full_bridge`, `flyback`, `push_pull`, `cllc` and `bidirectional_cll` studies and `study.schematic` on template studies); a file of version 1 to 10 that uses one of them is an error |
| 11 → 12 | Only the version (version 12 adds `transformer`, `load_profile.rainflow_hysteresis` / `lifetime` and the inductor keys `steinmetz_t`, `mu_bias`, `c_th`); a file of version 1 to 11 that uses one of them is an error |
| 12 → 13 | An own-circuit `study.sweep` becomes the top-level `sweep` with one `values` axis (`tests/data/v12_circuit_sweep.jouleon`, `tests/sweep.rs`); a file of version 1 to 12 with a top-level `sweep` is an error |
| 13 → 14 | Only the version (version 14 adds `study.analysis.controller`); a file of version 1 to 13 that has one is an error |
| 14 → 15 | Only the version (version 15 adds `study.inductor` outside the buck and `simulation.esr`); a file of version 1 to 14 that uses one of them is an error |
| 15 → 16 | Only the version (version 16 adds the symbol kind `lisn`, `symbol.parasitics` and `study.analysis.emc`); a file of version 1 to 15 that uses one of them is an error |
| 16 → 17 | Only the version (version 17 adds the symbol kind `cm_choke`, more parasitic values, `study.analysis.passives`, IGBTs and `r_th` in `study.analysis.emc.edges`, and `study.analysis.emc.filter`); a file of version 1 to 16 that uses one of them is an error |
| 17 → 18 | Only the version (version 18 adds `study.analysis.emc.radiated`); a file of version 1 to 17 that has it is an error |
| 18 → 19 | Only the version (version 19 adds `circuit` to the sources of `study.analysis.emc.radiated`); a file of version 1 to 18 that has it is an error |
| 19 → 20 | Only the version (version 20 adds non-linear inductors and capacitors, the thermal symbols, `junction_over_time` and `circuit_channels`); a file of version 1 to 19 that has one of them is an error |
| 20 → 21 | Only the version (version 21 adds `kind` of a controller output, comparators, the symbol kind `thyristor` and `study.analysis.frequency_response`); a file of version 1 to 20 that has one of them is an error |
| 21 → 22 | Only the version (version 22 adds `study.operating_point.l_lk` of the push-pull, `c_oss` of the flyback and `electrical.e_on_tc` / `e_off_tc` of an embedded MOSFET); a file of version 1 to 21 that has one of them is an error |
| 22 → 23 | Only the version (version 23 adds `electrical.freewheel` of an embedded MOSFET and `diode.recovery_free` of an embedded IGBT); a file of version 1 to 22 that has one of them is an error |
| 23 → 24 | Only the version (version 24 adds `tc` and `t_ref` of a resistor and a resistor as `device` of `device_heat`); a file of version 1 to 23 that has one of them is an error |

Golden files of versions 1 to 8: `crates/jouleon-io/tests/golden/v1.jouleon` to `v8.jouleon`
(all the reference case `topology/buck-48v-12v-20a-si`; v7 with an embedded copy of the
part), tested in `crates/jouleon-io/tests/golden.rs`; versions 9, 10 and 11 are covered by
`crates/jouleon-io/tests/v9.rs`, `v10.rs` and `v11.rs` (stored files
`tests/data/v11_dab.jouleon`, `tests/data/v11_buck_schematic.jouleon`). Example with an embedded part:
[`examples/projects/user-component.jouleon`](../examples/projects/user-component.jouleon).

## Git workspaces

Since Jouleon 3.0 (Git support G1/G2, #352, #353) projects and the user's own part library can
live in a **Git workspace**: an ordinary Git repository with a fixed layout, which the app syncs
between devices (user guide, chapter "Sync and versions with Git" in
[jouleon-app](https://github.com/jouleon/jouleon-app/blob/main/docs/user/README.md)). The project
format was unchanged by it; the library file format is version 5 (version 4 added the record
file). Layout, manifest and merge: `jouleon_io::workspace`
([jouleon-io](https://github.com/jouleon/jouleon-io), `src/workspace.rs`); record files:
`jouleon_library` (`src/file.rs`); Git operations: [jouleon-vcs](https://github.com/jouleon/jouleon-vcs).

### Layout

```text
jouleon-workspace.json        manifest (below)
projects/<slug>.jouleon       one project per file, the project format of this document
library/parts/<file>.json     one library record (MOSFET or IGBT) per file
.gitignore                    written by Jouleon: .jouleon-cache/, *.tmp, *.jouleon.bak
.gitattributes                written by Jouleon: merge driver and LF line endings
.jouleon-cache/               results and clones of pinned libraries; never committed
```

- `<slug>` comes from the project name: lower-case ASCII letters and digits, every other run of
  characters one `-`, German umlauts and ß spelled out (`ä` → `ae`, `ß` → `ss`), at most 60
  bytes, `project` if nothing is left (`project_slug`, `project_path`).
- `<file>` is the record id with every byte other than ASCII letters, digits, `-`, `_` and a
  `.` that is not the first character written as `%XX` (`record_file_name`); two ids that
  differ only in letter case are refused, so that they cannot overwrite each other on Windows
  and Android.
- **Results are never stored in the workspace.** A project file holds inputs only; results are
  recalculated after a pull. Datasheet PDFs, AI models and other binary files stay outside.

### Manifest `jouleon-workspace.json`

```json
{
  "format_version": 1,
  "name": "Power stage team",
  "libraries": [
    { "name": "team-parts", "url": "https://github.com/acme/team-parts.git", "tag": "library/v1.3.0" }
  ]
}
```

| Key | Type | Meaning |
|-----|------|---------|
| `format_version` | integer | Version of the manifest format, currently `1`; another version is `IoError::UnsupportedVersion` |
| `name` | string | Display name of the workspace; must not be blank |
| `libraries` | array, optional (default empty) | Team libraries: other workspaces whose parts this one uses, read-only, each pinned at a tag |
| `libraries[].name` | string | Short name, unique in the manifest (case-insensitive); letters, digits, `-`, `_` and `.` only, not starting with `.`; also the folder of its clone below `.jouleon-cache/libraries/` |
| `libraries[].url` | string | Clone URL (https or a local folder) |
| `libraries[].tag` | string | Tag the parts are read from, e.g. `library/v1.3.0` |

The manifest is written with `format_version` first, 2-space indentation and a trailing newline
(`WorkspaceManifest::to_json`).

### Canonical files

Every file Jouleon writes into a workspace is **canonical JSON**: keys in a fixed order, numbers
in their shortest round-trip form, one value per line, LF line endings. The same content always
gives the same bytes (save → load → save is identical for every example project), and changing
one value changes one line. Project files use `ProjectDocument::to_json` (no trailing newline,
compatibility promise 4 above); manifest and record files end with a newline.

### Library record files (since library format 4)

One record per file, the record's fields after `format_version` and `kind`
(`jouleon_library::write_record` / `read_record`):

```json
{
  "format_version": 5,
  "kind": "mosfet",
  "id": "example-fixture-si-60v",
  "description": "Generic 60 V silicon MOSFET (example values, test fixture)",
  ...
  "source": { "kind": "example" }
}
```

- `kind` is `mosfet` (a `parts` record of the library file) or `igbt` (an `igbts` record).
  The fields are those of the library file format, with the same provenance rules: every
  record has a `source`.
- `library_record_files` and `library_from_record_files` split a whole library into record
  files and join them again. A new workspace converts the app's `user_library.json` once into
  `library/parts/` (the single library file keeps its shape; library format 3 → 4 needs no
  migration).

### `.gitignore` and `.gitattributes`

A new workspace gets both files (`GITIGNORE`, `GITATTRIBUTES`):

```text
# .gitattributes
*.jouleon text eol=lf merge=jouleon
library/**/*.json text eol=lf merge=jouleon
jouleon-workspace.json text eol=lf merge=jouleon
```

`eol=lf` keeps the files canonical on Windows checkouts. `merge=jouleon` names the **merge by
meaning**: objects are merged key by key, arrays of objects by their `id`, `name` or `part`,
everything else as one value; only the same value changed differently on both sides is a
conflict. The app merges this way itself. For command-line Git the driver is registered once
per clone:

```bash
git config merge.jouleon.name "Jouleon merge by meaning"
git config merge.jouleon.driver "jouleon merge %O %A %B --path %P"
```

`jouleon merge BASE OURS THEIRS` writes the result into OURS and exits with 0; on a conflict it
leaves OURS unchanged, lists the conflicts on stderr and exits with 1, so Git marks the file as
conflicted. `jouleon diff OLD NEW` lists the changes in readable form, e.g.
`study.operating_point.f_sw: 200 kHz → 250 kHz`. Neither calculates anything.

### Tags

Released versions are annotated Git tags:

| Tag | Released item |
|-----|---------------|
| `project/<slug>/vX.Y.Z` | the project `projects/<slug>.jouleon` |
| `library/vX.Y.Z` | the workspace's library (`library/parts/`); team libraries are pinned at these tags |

`X.Y.Z` is a version without pre-release or build part. A tagged version opens read-only and can
be compared with another version or the current state.

## Rust API (`jouleon-io`)

- `ProjectDocument::from_json` / `to_json`: the whole file, with components. Use it for
  every file that may contain imported parts.
- `Project::from_json` / `to_json`: the project without components (existing API); a file
  with embedded components is `IoError::Unsupported` here.
- `resolve_component(&components, id)`, `ProjectDocument::resolve_component`,
  `ProjectDocument::resolve_parts`: the lookup above, returning the record and its origin
  (`project` or `builtin`).
- `templates()`, `TemplateTopology`, `template_default_project`, `template_value` /
  `set_template_value`, `template_parts` / `set_template_parts`, `Study::template_schematic`,
  `schematic::templates::template_schematic`: the template registry and generic access to
  template studies (version 11).
- `evaluate_mission`, `optimize` / `sweep`, `evaluate_magnetics_design` /
  `propose_magnetics_design`, `parse_load_profile_csv`, `set_parameter`: the 2.x studies.
- `evaluate_document` (and `…_with_waveforms`, `…_with_waveforms_observed`): evaluation with
  the embedded components. `evaluate(&Project)` resolves in the built-in library only.
