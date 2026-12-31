//! The example projects of the umbrella repository (`examples/projects`) carry the current
//! schematic layout of their study. Their copies in the app (`app/assets/examples` of the repo
//! jouleon-app, since the multi-repo split R5 #324) are checked by `scripts/test-data.sh`.
//!
//! Moved here from `jouleon-io/tests/template_schematic.rs` (multi-repo split, #319): the files
//! belong to the umbrella repository, so the check runs in its crate `jouleon-cli`.

/// `a` and `b` are the same JSON document, numbers equal to 1e-12 relative.
fn assert_json_close(a: &str, b: &str, what: &str) {
    fn walk(a: &serde_json::Value, b: &serde_json::Value, at: &str, what: &str) {
        use serde_json::Value as V;
        match (a, b) {
            (V::Number(x), V::Number(y)) => {
                let (x, y) = (x.as_f64().unwrap(), y.as_f64().unwrap());
                assert!(
                    (x - y).abs() <= 1e-12 * x.abs().max(y.abs()),
                    "{what}: {at}: {x} != {y}"
                );
            }
            (V::Array(x), V::Array(y)) => {
                assert_eq!(x.len(), y.len(), "{what}: {at}");
                for (k, (p, q)) in x.iter().zip(y).enumerate() {
                    walk(p, q, &format!("{at}/{k}"), what);
                }
            }
            (V::Object(x), V::Object(y)) => {
                let kx: Vec<_> = x.keys().collect();
                let ky: Vec<_> = y.keys().collect();
                assert_eq!(kx, ky, "{what}: {at}");
                for (k, p) in x {
                    walk(p, &y[k], &format!("{at}/{k}"), what);
                }
            }
            _ => assert_eq!(a, b, "{what}: {at}"),
        }
    }
    let pa: serde_json::Value = serde_json::from_str(a).unwrap();
    let pb: serde_json::Value = serde_json::from_str(b).unwrap();
    walk(&pa, &pb, "", what);
}

/// The example projects are files of the current format; the stored schematic of a template study
/// is the current layout of the study (`controlled-buck`, `hysteresis-buck`,
/// `cllc-frequency-control`, `dab-phase-control`, `emc-*`, `mains-rectifier`, `thyristor-bridge*`,
/// `inverter-leg-temperature` and `heatsink-warm-up` are own circuits, drawn by hand). Run with `JOULEON_UPDATE_EXAMPLES=1` to rewrite them after a change of
/// a layout, then `scripts/test-data.sh --sync --repo ../jouleon-app` to update the app's copies.
#[test]
fn example_projects_carry_a_current_schematic() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let update = std::env::var_os("JOULEON_UPDATE_EXAMPLES").is_some();
    let (mut templates, mut own) = (0, 0);
    for entry in std::fs::read_dir(root.join("examples/projects")).unwrap() {
        let path = entry.unwrap().path();
        if path.extension().is_none_or(|e| e != "jouleon") {
            continue;
        }
        let name = path.file_name().unwrap().to_owned();
        let text = std::fs::read_to_string(&path).unwrap();
        let mut doc = jouleon_io::ProjectDocument::from_json(&text).unwrap();
        doc.refresh_template_schematic().unwrap();
        let fresh = doc.to_json().unwrap();
        if update {
            std::fs::write(&path, &fresh).unwrap();
        }
        // Numbers are compared to 1e-12 relative: the layout values come from libm functions
        // (sin, cos, exp), whose last bit differs between platforms and toolchains (seen on
        // the CI runner: winding i0 of the B6 example in the last digit). Everything else must
        // match exactly.
        assert_json_close(
            &std::fs::read_to_string(&path).unwrap(),
            &fresh,
            &format!("{name:?}: stale (JOULEON_UPDATE_EXAMPLES=1 rewrites it)"),
        );
        assert!(fresh.contains("\"format_version\": 23"), "{name:?}");
        if matches!(doc.project.study, jouleon_io::Study::Circuit { .. }) {
            own += 1;
        } else {
            assert!(doc.project.study.template_schematic().is_some(), "{name:?}");
            templates += 1;
        }
    }
    assert_eq!((templates, own), (14, 12));
}

/// No example opens with a saturated core, whose results the app itself calls not valid (#454).
/// Covers the studies made from a template and the inductors of the own circuits.
#[test]
fn no_example_has_a_saturated_core() {
    use jouleon_core::losses::LossWarning;

    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../examples/projects");
    let mut checked = 0;
    for entry in std::fs::read_dir(root).unwrap() {
        let path = entry.unwrap().path();
        if path.extension().is_none_or(|e| e != "jouleon") {
            continue;
        }
        let name = path.file_name().unwrap().to_owned();
        let text = std::fs::read_to_string(&path).unwrap();
        let doc = jouleon_io::ProjectDocument::from_json(&text).unwrap();
        if matches!(doc.project.study, jouleon_io::Study::Circuit { .. }) {
            let run = jouleon_io::simulate_circuit_document(&doc, &mut |_| {
                jouleon_core::circuit::Control::Continue
            })
            .unwrap();
            for p in &run.passives {
                assert!(!p.saturates(), "{name:?}: {p:?}");
            }
        } else {
            let r = jouleon_io::evaluate_document(&doc).unwrap();
            let saturated =
                |w: &&LossWarning| matches!(w, LossWarning::FluxDensityAboveSaturation { .. });
            assert_eq!(r.warnings.iter().find(saturated), None, "{name:?}");
        }
        checked += 1;
    }
    assert_eq!(checked, 25);
}

/// `full-bridge-dc-dc.jouleon`: 800 V to 400 V, 25 A, with the datasheet values of the two Navitas
/// MOSFETs of the library.
///
/// Expected values without the code under test: currents of `closed()` in
/// `tests/oracle/v23_full_bridge.py` for the operating point (switch RMS 10.955 190 A, rectifier
/// RMS 17.617 919 A, turn-off currents I_p/n and I_0/n), P = R_DS(on)(T_j)·I_rms² +
/// E_off·(I/35 A)·f_sw, zero-voltage turn-on, and the fixed point T_j = 40 °C + P·(R_th,jc + 2 K/W).
/// G3R40MT12K: 40 mΩ (57 mΩ at 175 °C), E_off 70 µJ at 35 A and 800 V, 0.53 K/W; G3F25MT06K:
/// 20.5 mΩ (27 mΩ at 175 °C), 0.51 K/W.
#[test]
fn full_bridge_with_the_navitas_mosfets_matches_the_hand_calculation() {
    let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../examples/projects/full-bridge-dc-dc.jouleon");
    let text = std::fs::read_to_string(path).unwrap();
    let doc = jouleon_io::ProjectDocument::from_json(&text).unwrap();
    let r = jouleon_io::evaluate_document(&doc).unwrap();
    assert_eq!(r.devices.len(), 8);
    for d in &r.devices {
        let (part, loss, t_j) = if d.part.starts_with("primary_a") {
            ("G3R40MT12K", 8.742_809_1, 62.119_307)
        } else if d.part.starts_with("primary_b") {
            ("G3R40MT12K", 8.214_422_1, 60.782_488)
        } else {
            ("G3F25MT06K", 6.794_142_6, 57.053_298)
        };
        assert_eq!(doc.project.part(&d.part).unwrap().library_id, part);
        let p = d.conduction + d.switching + d.reverse_recovery;
        assert!((p - loss).abs() < 1e-6 * loss, "{}: {p} W", d.part);
        assert!((d.t_j - t_j).abs() < 1e-5, "{}: {} °C", d.part, d.t_j);
    }
    // The simulated circuit (mode 3) has the on-state drops, the magnetizing current and the
    // rectifier snubber that the hand calculation leaves out: total within 1 %.
    let mut shooting = doc.clone();
    shooting.project.simulation.mode = jouleon_io::SimulationMode::Shooting;
    let total = jouleon_io::evaluate_document(&shooting).unwrap().total_loss;
    assert!((total - 61.091).abs() < 0.01 * 61.091, "{total} W");
}

/// `controlled-buck.jouleon`: the script holds 12 V before and after the load step from 10 A to
/// 20 A at 2 ms, and the output voltage dips in between.
///
/// Expected duty cycle in the steady state, from the volt-second balance of the inductor with
/// R_DS(on)(T_j) of the two switches (each conducts for its share of the period, both at the mean
/// current I = V_ref/R): V_in·D = V_ref + I·(D·r_HS + (1 − D)·r_LS). Both values lie between the
/// cold 4 mΩ and 2 × that value, so D is in (12 + 4 mΩ·I)/48 … (12 + 8 mΩ·I)/48. The sample is
/// taken at the start of the period, where the output voltage is off its mean by less than the
/// ripple.
#[test]
fn controlled_buck_holds_the_output_voltage_through_the_load_step() {
    let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../examples/projects/controlled-buck.jouleon");
    let text = std::fs::read_to_string(path).unwrap();
    let doc = jouleon_io::ProjectDocument::from_json(&text).unwrap();
    let run = jouleon_io::simulate_circuit_document(&doc, &mut |_| {
        jouleon_core::circuit::Control::Continue
    })
    .unwrap();
    let trace = run.run.controller.unwrap();
    let (t, v, d) = (
        &trace.times,
        &trace.inputs[0].values,
        &trace.outputs[0].values,
    );
    let step = t.iter().position(|&t| t >= 2e-3 - 1e-9).unwrap();
    for (k, i) in [(step, 10.0), (t.len() - 1, 20.0)] {
        assert!((v[k] - 12.0).abs() < 0.03, "v({}) = {}", t[k], v[k]);
        let (low, high) = ((12.0 + 4e-3 * i) / 48.0, (12.0 + 8e-3 * i) / 48.0);
        assert!(
            d[k] > low - 2e-4 && d[k] < high + 2e-4,
            "d({}) = {}, expected {low} to {high}",
            t[k],
            d[k]
        );
    }
    let dip = v[step..].iter().copied().fold(f64::INFINITY, f64::min);
    assert!((11.0..11.6).contains(&dip), "dip to {dip} V");
    assert_eq!(run.devices.len(), 2);
}

/// `inverter-leg-temperature.jouleon`: phase leg with sine PWM at a saturating inductor, on a drawn heat
/// sink; junction temperatures over three periods of 50 Hz, started in the steady state.
///
/// Expected values without the code under test, with the data of `example-igbt-1200v-100a`:
/// - conduction loss of an IGBT with sine PWM (application-note formula):
///   V_0·Î·(1/(2π) + m·cos φ/8) + r·Î²·(1/8 + m·cos φ/(3π)), V_0 and r at the mean T_j,
///   Î = m·300 V/|R + jωL| with m = 0.9, R = 4 Ω, L = 2 mH; the 1 V of the devices and the saturation change
///   Î by less than 1 %;
/// - mean temperatures from the drawn resistances: sink = 40 °C + 0.25 K/W·ΣP, T_j = sink + (R_cs + R_jc)·P
///   with 0.1 K/W and 0.3 K/W for an IGBT, 0.2 K/W and 0.5 K/W for a diode. The run starts in the steady
///   state of the losses at the mean temperatures; its own losses are 0.8 % higher (r and the switching
///   energies rise with T_j while the current is high), which the heat sink does not follow within three
///   periods: up to 0.2 K;
/// - the junction swings with 50 Hz, so its peak lies clearly above the mean.
#[test]
fn inverter_leg_temperatures_match_the_hand_calculation() {
    let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../examples/projects/inverter-leg-temperature.jouleon");
    let project: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap();
    let r = jouleon_ai::tools::call(
        "circuit_losses",
        &serde_json::json!({"project": project, "max_points": 0}),
    )
    .unwrap();
    let get = |k: usize, name: &str| r["devices"][k][name].as_f64().unwrap();
    let sink = 40.0 + 0.25 * r["device_loss_w"].as_f64().unwrap();
    let pi = std::f64::consts::PI;
    let (m, x) = (0.9, 2.0 * pi * 50.0 * 2e-3);
    let z = f64::hypot(4.0, x);
    let (i, m_cos) = (m * 300.0 / z, m * 4.0 / z);
    for k in 0..4 {
        let diode = k % 2 == 1;
        let r_th = if diode { 0.2 + 0.5 } else { 0.1 + 0.3 };
        let (t_j, p) = (get(k, "t_j_c"), get(k, "total_w"));
        let expected = sink + r_th * p;
        assert!((t_j - expected).abs() < 0.25, "{k}: {t_j} != {expected} °C");
        let ripple = get(k, "t_j_peak_c") - t_j;
        assert!(ripple > 2.0 && ripple < 15.0, "{k}: {ripple} K");
        if !diode {
            let (v_0, r_on) = (
                0.8 - 1e-3 * (t_j - 25.0),
                0.01 * (1.0 + 0.004 * (t_j - 25.0)),
            );
            let p =
                v_0 * i * (0.5 / pi + m_cos / 8.0) + r_on * i * i * (0.125 + m_cos / (3.0 * pi));
            let got = get(k, "conduction_w");
            assert!((got - p).abs() < 0.02 * p, "{k}: {got} != {p} W");
        }
    }
}

/// `emc-half-bridge.jouleon`: half bridge at a 50 µH network, about 35 dB above class A.
///
/// Expected levels: `tests/ngspice/conducted_emission.py` of jouleon-core (ngspice 42) with 50 µH
/// instead of 5 µH in both networks; 21 periods. The script has the MOSFET of the
/// reference case `emc/half-bridge-5uh`, which replaces the one of the example here.
#[test]
fn emc_half_bridge_matches_ngspice() {
    use jouleon_core::emc::Trace;

    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let read = |p: &str| -> serde_json::Value {
        serde_json::from_str(&std::fs::read_to_string(root.join(p)).unwrap()).unwrap()
    };
    let mut project = read("examples/projects/emc-half-bridge.jouleon");
    let case = read("tests/reference/emc/half-bridge-5uh/case.json");
    project["study"]["analysis"]["emc"]["edges"] =
        case["input"]["project"]["study"]["analysis"]["emc"]["edges"].clone();
    let project = jouleon_io::Project::from_json(&project.to_string()).unwrap();
    let r = jouleon_io::emc::analyse_project_emission(&project, None, &mut |_| {
        jouleon_core::circuit::Control::Continue
    })
    .unwrap();
    let d = &r.disturbance;
    let traces = [
        Trace::Line1,
        Trace::Line2,
        Trace::Common,
        Trace::Differential,
    ];
    #[rustfmt::skip]
    let ngspice = [
        (3.0, [108.27, 109.31, 108.81, 84.90]),
        (5.0, [108.34, 106.76, 107.58, 87.21]),
        (10.0, [102.97, 96.94, 99.37, 95.70]),
        (11.0, [102.89, 101.62, 101.69, 93.48]),
        (51.0, [90.64, 92.38, 91.00, 82.69]),
        (100.0, [85.21, 86.36, 75.75, 85.37]),
        (201.0, [85.68, 89.29, 74.90, 87.62]),
        (300.0, [97.00, 97.95, 72.86, 97.49]),
    ];
    for (k, want) in ngspice {
        let at = d.f.iter().position(|f| (f - k * 1e5).abs() < 1.0).unwrap();
        for (trace, want) in traces.into_iter().zip(want) {
            let level = d.levels(trace)[at];
            assert!(
                (level - want).abs() < 0.25,
                "{k}, {trace:?}: {level} dBµV instead of {want}"
            );
        }
    }
}

/// Emission of an example project with its own edges and limits.
fn emission_of(name: &str) -> (jouleon_io::Project, jouleon_io::emc::EmissionAnalysis) {
    let path = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../examples/projects")
        .join(name);
    let project = jouleon_io::Project::from_json(&std::fs::read_to_string(path).unwrap()).unwrap();
    let r = jouleon_io::emc::analyse_project_emission(&project, None, &mut |_| {
        jouleon_core::circuit::Control::Continue
    })
    .unwrap();
    (project, r)
}

/// `emc-half-bridge-filter.jouleon` is `emc-half-bridge.jouleon` with a filter: above the limit
/// without, below it with the filter, with the margins of `examples/projects/README.md`.
#[test]
fn emc_filter_example_brings_the_half_bridge_below_the_limit() {
    let (bare, before) = emission_of("emc-half-bridge.jouleon");
    let (filtered, after) = emission_of("emc-half-bridge-filter.jouleon");
    let (before, after) = (
        before.smallest_margin().unwrap(),
        after.smallest_margin().unwrap(),
    );
    assert!((before + 48.3).abs() < 1.0, "{before} dB");
    assert!((after - 12.1).abs() < 1.0, "{after} dB");
    // The same converter: every part of the first project is in the second one, with the same edges.
    let circuit = |p: &jouleon_io::Project| match &p.study {
        jouleon_io::Study::Circuit {
            schematic,
            analysis,
            ..
        } => (schematic.clone(), analysis.emc.clone().unwrap().edges),
        _ => unreachable!(),
    };
    let ((a, edges_a), (b, edges_b)) = (circuit(&bare), circuit(&filtered));
    assert_eq!(edges_a, edges_b);
    for s in a.symbols.iter().filter(|s| !s.name.is_empty()) {
        let t = b.symbols.iter().find(|t| t.name == s.name).unwrap();
        assert_eq!(
            (&s.data, &s.parasitics),
            (&t.data, &t.parasitics),
            "{}",
            s.name
        );
    }
}

/// `emc-isolated-bridge.jouleon`: the capacitance between the windings carries common-mode current.
#[test]
fn emc_isolated_bridge_is_above_the_limit_in_the_common_mode() {
    let (_, r) = emission_of("emc-isolated-bridge.jouleon");
    assert!(r.smallest_margin().unwrap() < -40.0);
    let worst = &r.margins[0].worst[0];
    let at = |t| {
        let d = &r.disturbance;
        let i = d.f.iter().position(|f| (f - worst.f).abs() < 1.0).unwrap();
        d.levels(t)[i]
    };
    use jouleon_core::emc::Trace;
    assert!(at(Trace::Common) > at(Trace::Differential));
}
