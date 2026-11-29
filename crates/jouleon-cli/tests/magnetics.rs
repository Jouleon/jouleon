//! End-to-end tests for `jouleon magnetics <file>`: the binary runs the shared tool
//! `magnetics_losses`; `--json` prints its result unchanged, the summary shows its numbers.

use std::path::Path;
use std::process::{Command, Output, Stdio};

use serde_json::Value;

fn case_input(id: &str) -> Value {
    let path = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../tests/reference/losses")
        .join(id)
        .join("case.json");
    let case: Value = serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap();
    case["input"].clone()
}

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

#[test]
fn magnetics_json_prints_the_tool_result() {
    let input = case_input("winding-harmonic-triangle");
    let out = run(&["magnetics", "--json", "-"], &input.to_string());
    assert_eq!(out.status.code(), Some(0), "{out:?}");
    let got: Value = serde_json::from_slice(&out.stdout).unwrap();
    let want = jouleon_ai::tools::call("magnetics_losses", &input).unwrap();
    assert_eq!(got, want);
}

#[test]
fn magnetics_summary_shows_the_tool_numbers() {
    let input = case_input("copper-tc");
    let want = jouleon_ai::tools::call("magnetics_losses", &input).unwrap();
    let out = run(&["magnetics", "-"], &input.to_string());
    assert_eq!(out.status.code(), Some(0), "{out:?}");
    let text = String::from_utf8(out.stdout).unwrap();
    let p = format!(
        "P_winding = {:.6} W",
        want["winding"]["p_winding_w"].as_f64().unwrap()
    );
    assert!(text.contains(&p), "{text}");
    assert!(text.contains("120 °C"), "{text}");
}

#[test]
fn magnetics_invalid_input_exits_2() {
    let out = run(&["magnetics", "-"], "{}");
    assert_eq!(out.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&out.stderr).contains("core, winding or both"));
    let out = run(&["magnetics", "-"], "not json");
    assert_eq!(out.status.code(), Some(2));
}
