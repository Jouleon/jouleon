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
/// is the current layout of the study (`controlled-buck` is an own circuit, drawn by hand). Run with `JOULEON_UPDATE_EXAMPLES=1` to rewrite them after a change of a layout,
/// then `scripts/test-data.sh --sync --repo ../jouleon-app` to update the app's copies.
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
        assert!(fresh.contains("\"format_version\": 14"), "{name:?}");
        if matches!(doc.project.study, jouleon_io::Study::Circuit { .. }) {
            own += 1;
        } else {
            assert!(doc.project.study.template_schematic().is_some(), "{name:?}");
            templates += 1;
        }
    }
    assert_eq!((templates, own), (14, 1));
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
