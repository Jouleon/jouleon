//! The example projects of the umbrella repository (`examples/projects`) and their copies in
//! the app (`app/assets/examples`) carry the current schematic layout of their study.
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

/// The example projects are format-11 files whose stored schematic is the current layout of
/// their study, and `app/assets/examples` holds the same files. Run with
/// `JOULEON_UPDATE_EXAMPLES=1` to rewrite both after a change of a layout.
#[test]
fn example_projects_carry_a_current_schematic() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let update = std::env::var_os("JOULEON_UPDATE_EXAMPLES").is_some();
    let mut n = 0;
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
        let asset = root.join("app/assets/examples").join(&name);
        if update {
            std::fs::write(&path, &fresh).unwrap();
            std::fs::write(&asset, &fresh).unwrap();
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
        assert_eq!(
            std::fs::read_to_string(&asset).unwrap(),
            std::fs::read_to_string(&path).unwrap(),
            "{name:?}: app asset"
        );
        assert!(fresh.contains("\"format_version\": 13"), "{name:?}");
        assert!(doc.project.study.template_schematic().is_some(), "{name:?}");
        n += 1;
    }
    assert_eq!(n, 14);
}
