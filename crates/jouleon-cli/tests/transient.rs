//! End-to-end tests for `jouleon transient <file>`: the binary prints the result of the shared
//! tools `transient_simulate` / `periodic_steady_state` for the JSON input file unchanged.

use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};

use serde_json::Value;

fn case_input(id: &str) -> Value {
    let path = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../tests/reference/transient")
        .join(id)
        .join("case.json");
    let case: Value = serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap();
    case["input"].clone()
}

fn temp_file(name: &str, text: &str) -> PathBuf {
    let p = std::env::temp_dir().join(format!(
        "jouleon-transient-{name}-{}.json",
        std::process::id()
    ));
    std::fs::write(&p, text).unwrap();
    p
}

fn run(args: &[&str], stdin: Option<&str>) -> Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    if let Some(s) = stdin {
        use std::io::Write;
        child.stdin.take().unwrap().write_all(s.as_bytes()).unwrap();
    }
    child.wait_with_output().unwrap()
}

#[test]
fn transient_prints_the_tool_result() {
    let input = case_input("rc-step");
    let file = temp_file("rc", &input.to_string());
    let out = run(&["transient", file.to_str().unwrap()], None);
    let _ = std::fs::remove_file(&file);
    assert_eq!(out.status.code(), Some(0), "{out:?}");
    let got: Value = serde_json::from_slice(&out.stdout).unwrap();
    let want = jouleon_ai::tools::call("transient_simulate", &input).unwrap();
    assert_eq!(got, want);
}

#[test]
fn transient_periodic_reads_stdin() {
    let input = case_input("half-bridge-ss");
    let out = run(
        &["transient", "--periodic", "--compact", "-"],
        Some(&input.to_string()),
    );
    assert_eq!(out.status.code(), Some(0), "{out:?}");
    let text = String::from_utf8(out.stdout).unwrap();
    assert_eq!(text.trim().lines().count(), 1);
    let got: Value = serde_json::from_str(&text).unwrap();
    let want = jouleon_ai::tools::call("periodic_steady_state", &input).unwrap();
    assert_eq!(got, want);
}

#[test]
fn transient_errors_exit_with_code_2() {
    let out = run(&["transient", "/no/such/file.json"], None);
    assert_eq!(out.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&out.stderr).contains("cannot read"));

    let out = run(&["transient", "-"], Some("{ not json"));
    assert_eq!(out.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&out.stderr).contains("not valid JSON"));

    let out = run(&["transient", "-"], Some(r#"{"t_stop": 1e-3}"#));
    assert_eq!(out.status.code(), Some(2));
    let err = String::from_utf8_lossy(&out.stderr);
    assert!(
        err.contains("transient_simulate") && err.contains("circuit.elements"),
        "{err}"
    );
}

#[test]
fn transient_timing_adds_only_compute_time() {
    let input = case_input("rc-step");
    let out = run(
        &["transient", "--compact", "--timing", "-"],
        Some(&input.to_string()),
    );
    assert_eq!(out.status.code(), Some(0), "{out:?}");
    let mut got: Value = serde_json::from_slice(&out.stdout).unwrap();
    let t = got
        .as_object_mut()
        .unwrap()
        .remove("compute_time_s")
        .expect("compute_time_s with --timing");
    let t = t.as_f64().unwrap();
    assert!(t > 0.0 && t < 60.0, "compute_time_s = {t}");
    let want = jouleon_ai::tools::call("transient_simulate", &input).unwrap();
    assert_eq!(got, want);
}
