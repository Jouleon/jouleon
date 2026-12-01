//! End-to-end tests for `jouleon field2d thermal|transient <file>`: the binary runs the shared
//! tools `field2d_thermal` / `field2d_transient` and prints their result unchanged.

use std::process::{Command, Output, Stdio};

use serde_json::{json, Value};

fn run(args: &[&str], stdin: &str) -> Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    {
        use std::io::Write;
        child
            .stdin
            .take()
            .unwrap()
            .write_all(stdin.as_bytes())
            .unwrap();
    }
    child.wait_with_output().unwrap()
}

fn wire() -> Value {
    json!({
        "template": "insulated_round_wire",
        "geometry": { "r_wire": 1e-3, "r_insulation": 2e-3 },
        "materials": { "lambda_wire": 400.0, "lambda_insulation": 0.2 },
        "boundary": { "h": 10.0, "t_amb": 25.0 },
        "q": 1e7, "fineness": 0.25
    })
}

#[test]
fn field2d_thermal_prints_the_tool_result() {
    let input = wire();
    let out = run(
        &["field2d", "thermal", "--compact", "-"],
        &input.to_string(),
    );
    assert_eq!(out.status.code(), Some(0), "{out:?}");
    let got: Value = serde_json::from_slice(&out.stdout).unwrap();
    let want = jouleon_ai::tools::call("field2d_thermal", &input).unwrap();
    assert_eq!(got, want);
    let summary = String::from_utf8(out.stderr).unwrap();
    assert!(summary.contains("T_max"), "{summary}");
}

#[test]
fn field2d_msh_file_becomes_the_msh_argument() {
    let dir = std::env::temp_dir().join(format!("jouleon-field2d-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let msh = dir.join("square.msh");
    let text = "$MeshFormat\n2.2 0 8\n$EndMeshFormat\n$PhysicalNames\n2\n2 1 \"left\"\n\
                2 2 \"right\"\n$EndPhysicalNames\n$Nodes\n6\n1 0 0 0\n2 0.5 0 0\n3 1 0 0\n\
                4 0 1 0\n5 0.5 1 0\n6 1 1 0\n$EndNodes\n$Elements\n4\n3 2 2 1 1 1 2 5\n\
                4 2 2 1 1 1 5 4\n5 2 2 2 2 2 3 6\n6 2 2 2 2 2 6 5\n$EndElements\n";
    std::fs::write(&msh, text).unwrap();
    let input = json!({
        "template": "msh",
        "msh_materials": { "left": { "lambda": 1.0 }, "right": { "lambda": 2.0 } },
        "msh_boundaries": [
            { "from": [0.0, 0.0], "to": [0.0, 1.0], "type": "fixed_temperature", "t": 0.0 },
            { "from": [1.0, 0.0], "to": [1.0, 1.0], "type": "fixed_temperature", "t": 100.0 }
        ]
    });
    let out = run(
        &["field2d", "thermal", "--msh", msh.to_str().unwrap(), "-"],
        &input.to_string(),
    );
    assert_eq!(out.status.code(), Some(0), "{out:?}");
    let got: Value = serde_json::from_slice(&out.stdout).unwrap();
    let mut with_msh = input.clone();
    with_msh["msh"] = json!(text);
    assert_eq!(
        got,
        jouleon_ai::tools::call("field2d_thermal", &with_msh).unwrap()
    );
    let _ = std::fs::remove_dir_all(&dir);
}

#[test]
fn field2d_invalid_input_exits_with_usage_error() {
    let out = run(&["field2d", "transient", "-"], "{}");
    assert_eq!(out.status.code(), Some(2), "{out:?}");
    assert!(String::from_utf8(out.stderr)
        .unwrap()
        .contains("field2d_transient"));
    let out = run(&["field2d", "thermal", "-"], "not json");
    assert_eq!(out.status.code(), Some(2), "{out:?}");
}
