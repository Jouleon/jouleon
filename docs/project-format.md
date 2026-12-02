# Jouleon project format (`.jouleon`), version 11

Version 11 is the project format of Jouleon 2.3; version 7 was the format of Jouleon 1.x.
Version 8 (Jouleon 2.0) adds three optional sections (see [Version 8 additions](#version-8-additions-jouleon-2x)),
version 9 (Jouleon 2.1) the own-circuit study and version 10 (Jouleon 2.2) its library parts,
thermal coupling and sweep (see [Version 9 and 10 additions](#version-9-and-10-additions-jouleon-21-and-22)),
version 11 (Jouleon 2.3) seven new converter templates and a stored schematic on every
template study (see [Version 11 additions](#version-11-additions-jouleon-23)).
The tables below describe the 1.x core (version 7) that every later version keeps. This document describes every field and its
unit, the compatibility promise and the migration chain from version 1. The implementation is
`crates/jouleon-io` (`ProjectDocument`, `Project`); the development history of each version is
in [`crates/jouleon-io/SCHEMA.md`](../crates/jouleon-io/SCHEMA.md).

## Compatibility promise

1. **Every Jouleon reads every older file.** Files of versions 1 to 11 open and are
   migrated in memory to the current version (chain below). Saving writes the current version.
2. **A newer file is refused with a clear error, never half-read.** A file whose
   `format_version` is above what this Jouleon supports gives the typed error
   `IoError::UnsupportedVersion(v)` (`IoError::is_newer_version()` is `true`) with the message
   "project format version v is newer than this Jouleon supports (up to 11); update Jouleon to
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
| `format_version` | integer | – | yes | `10` (files of versions 1 to 9 are read and migrated) |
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

One of three variants (`type`).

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
| `c_out` | F | switching, shooting; buck, half bridge | Template output capacitor (required there, no default) |
| `f_out` | Hz | switching, shooting; B6 | Output frequency (required there, no default) |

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
| `electrical.e_on_ref`, `electrical.e_off_ref` | J | Turn-on / turn-off energy at the reference point |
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
built-in part is a validation error ("id … is already used by a part of the built-in
library"), so a project component never shadows a built-in one and the lookup order never has
to decide. An id that neither knows is an error when the project is evaluated. Magnetic core
materials (`inductor.core.material`) are resolved in the built-in library only.

## Version 8 additions (Jouleon 2.x)

All three are optional and written only when present, after `simulation` and before
`components`. Field-by-field description with units: [`crates/jouleon-io/SCHEMA.md`](../crates/jouleon-io/SCHEMA.md#version-8-jouleon-20).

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

Field-by-field description with units and examples: [`crates/jouleon-io/SCHEMA.md`](../crates/jouleon-io/SCHEMA.md#version-10-current-jouleon-22).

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

Field-by-field history: [`crates/jouleon-io/SCHEMA.md`](../crates/jouleon-io/SCHEMA.md#version-11-current-jouleon-23).
The authoritative list of every template's fields (key, SI unit, valid range, default, part
roles, simulation modes) is the template registry `jouleon_io::registry` (`templates()`); the
table below is its state at the start of v2.3.0. The topology tasks V23-CORE-02 … 06 may
refine their entries; they update this table with the registry.

**New study types.** Each has an `operating_point` object (SI numbers, required unless noted)
and its part roles (placement ids of `parts`; a role with positions is a JSON array in the
order given). `n` is always the turns ratio N_p/N_s (primary over secondary turns). A full
bridge lists leg a upper, leg a lower, leg b upper, leg b lower.

| `study.type` | `operating_point` keys (unit) | Part roles (kind) |
|---|---|---|
| `boost` | `v_in`, `v_out` (V), `i_out`, `i_ripple` (A), `f_sw` (Hz) | `high_side` (`mosfet` or `diode`), `low_side` (`mosfet`) |
| `dab` | `v_in`, `v_out` (V), `n` (1), `l_s` (H, referred to the primary), `phase_shift` (rad, −π/2 … π/2, > 0: power from primary to secondary), `f_sw` (Hz) | `primary`, `secondary`: 4 each (`mosfet`) |
| `full_bridge` (isolated phase-shifted full bridge) | `v_in`, `v_out` (V), `i_out` (A), `n` (1), `l_lk` (H, referred to the primary), `i_ripple` (A, output inductor), `f_sw` (Hz); optional `c_oss` (F, energy-equivalent output capacitance per primary switch, default 0, written only when not 0) | `primary`: 4 (`mosfet`), `rectifier`: 4 (`diode` or `mosfet`) |
| `flyback` | `v_in`, `v_out` (V), `i_out` (A), `n` (1), `l_m`, `l_lk` (H, referred to the primary), `v_clamp` (V, RCD clamp), `f_sw` (Hz) | `switch` (`mosfet`), `rectifier` (`diode` or `mosfet`) |
| `push_pull` | `v_in`, `v_out` (V), `i_out` (A), `n` (1, per half winding), `i_ripple` (A), `f_sw` (Hz) | `switches`: 2 (`mosfet`), `rectifier`: 2 (`diode` or `mosfet`) |
| `cllc` | `v_in`, `v_out` (V), `n` (1), `l_r1` (H), `c_r1` (F), `l_r2` (H), `c_r2` (F, both on the secondary side), `l_m` (H, referred to the primary), `f_sw` (Hz), optional `direction` (`forward`, the default, omitted when written; `reverse`: the secondary bridge drives) | `primary`, `secondary`: 4 each (`mosfet`) |
| `bidirectional_cll` (C_s–L_s series, L_p magnetizing; Hillers, Christen, Biela, EPE-PEMC 2012) | `v_in`, `v_out` (V), `n` (1), `c_s` (F), `l_s` (H), `l_p` (H, referred to the primary), `f_sw` (Hz), optional `direction` as for `cllc` | `primary`, `secondary`: 4 each (`mosfet`) |

Until its topology task is done a new study opens, validates and saves, but evaluating it in
any mode is `IoError::Unsupported` (the registry entry has `implemented: false`). For the
resonant templates both DC sides are fixed and `f_sw` sets the transferred power.

**Stored schematic.** Every template study (`buck`, `half_bridge`, `b6` and the new ones) may
hold `study.schematic`: the data of a `*.jsch.json` file without its own version, the
schematic shown for the template project. It is data only (the study is calculated from its
operating point by the converter templates); `jouleon_io::schematic::templates` lays it out
from the study. A symbol `part` in it must name an entry of `parts`, at most once.

**New project parameters** (sweeps, optimizer, load profiles): `phase_shift` (rad),
`turns_ratio` (1), `series_inductance` (H), `magnetizing_inductance` (H),
`resonant_capacitance` (F), mapped to the fields named in the registry.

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

Golden files of versions 1 to 8: `crates/jouleon-io/tests/golden/v1.jouleon` to `v8.jouleon`
(all the reference case `topology/buck-48v-12v-20a-si`; v7 with an embedded copy of the
part), tested in `crates/jouleon-io/tests/golden.rs`; versions 9, 10 and 11 are covered by
`crates/jouleon-io/tests/v9.rs`, `v10.rs` and `v11.rs` (stored files
`tests/data/v11_dab.jouleon`, `tests/data/v11_buck_schematic.jouleon`). Example with an embedded part:
[`examples/projects/user-component.jouleon`](../examples/projects/user-component.jouleon).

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
