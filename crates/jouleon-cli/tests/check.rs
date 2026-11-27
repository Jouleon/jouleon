//! End-to-end tests for `jouleon check <dir>`: runs the binary on temporary case directories and
//! checks exit codes, text and JSON output.

use std::path::{Path, PathBuf};
use std::process::{Command, Output};

use serde_json::Value;

/// A fresh, empty directory below the system temp dir, removed on drop.
struct TempDir(PathBuf);

impl TempDir {
    fn new(name: &str) -> Self {
        let p = std::env::temp_dir().join(format!("jouleon-check-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&p);
        std::fs::create_dir_all(&p).unwrap();
        TempDir(p)
    }
}

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

/// Writes a buck case whose only expectation is the duty cycle.
/// Independent expected value: D = V_out / V_in = 12 V / 48 V = 0.25 (ideal CCM buck).
fn write_case(root: &Path, name: &str, status: &str, tool: &str, duty: f64) {
    let dir = root.join(name);
    std::fs::create_dir_all(&dir).unwrap();
    let case = serde_json::json!({
        "id": name,
        "description": "duty cycle of a 48 V -> 12 V buck",
        "source": "closed form: D = V_out / V_in",
        "status": status,
        "tool": tool,
        "input": { "v_in": 48, "v_out": 12, "i_out": 20, "f_sw": 200e3,
                   "high_side": "example-si-100v", "low_side": "example-si-100v",
                   "r_th_case_ambient": 2.0 },
        "expected": [ { "path": "/duty", "value": duty, "rel_tol": 1e-12 } ]
    });
    std::fs::write(dir.join("case.json"), case.to_string()).unwrap();
}

fn jouleon(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .args(args)
        .output()
        .unwrap()
}

fn run(dir: &Path, json: bool) -> (i32, String) {
    let d = dir.to_str().unwrap();
    let out = if json {
        jouleon(&["check", d, "--json"])
    } else {
        jouleon(&["check", d])
    };
    (
        out.status.code().unwrap(),
        String::from_utf8(out.stdout).unwrap(),
    )
}

#[test]
fn all_passing_and_pending_exits_zero() {
    let t = TempDir::new("pass");
    write_case(&t.0, "area/good", "active", "buck_losses", 0.25);
    write_case(&t.0, "area/later", "pending", "not_implemented_yet", 1.0);

    let (code, text) = run(&t.0, false);
    assert_eq!(code, 0, "{text}");
    assert!(text.contains("PASS  area/good"), "{text}");
    assert!(text.contains("SKIP  area/later (pending)"), "{text}");
    assert!(text.contains("1 passed, 0 failed, 1 skipped"), "{text}");
}

#[test]
fn a_failing_case_exits_one() {
    let t = TempDir::new("fail");
    write_case(&t.0, "area/good", "active", "buck_losses", 0.25);
    write_case(&t.0, "area/bad", "active", "buck_losses", 0.5);

    let (code, text) = run(&t.0, false);
    assert_eq!(code, 1, "{text}");
    assert!(text.contains("FAIL  area/bad"), "{text}");
    assert!(text.contains("/duty: got 0.25, expected 0.5"), "{text}");

    let (code, out) = run(&t.0, true);
    assert_eq!(code, 1);
    let j: Value = serde_json::from_str(&out).unwrap();
    assert_eq!(j["ok"], false);
    assert_eq!(j["passed"], 1);
    assert_eq!(j["failed"], 1);
    assert_eq!(j["skipped"], 0);
    // Sorted by path: area/bad before area/good.
    assert_eq!(j["cases"][0]["id"], "area/bad");
    assert_eq!(j["cases"][0]["status"], "failed");
    assert_eq!(j["cases"][1]["status"], "passed");
}

#[test]
fn invalid_json_is_a_failure() {
    let t = TempDir::new("invalid");
    std::fs::create_dir_all(t.0.join("x")).unwrap();
    std::fs::write(t.0.join("x/case.json"), "{ not json").unwrap();
    let (code, text) = run(&t.0, false);
    assert_eq!(code, 1);
    assert!(text.contains("invalid JSON"), "{text}");
}

#[test]
fn empty_dir_exits_one() {
    let t = TempDir::new("empty");
    let (code, text) = run(&t.0, false);
    assert_eq!(code, 1);
    assert!(text.contains("no reference cases found"), "{text}");
}

#[test]
fn missing_dir_exits_two() {
    let t = TempDir::new("missing");
    let (code, _) = run(&t.0.join("does-not-exist"), false);
    assert_eq!(code, 2);
}

#[test]
fn repository_reference_cases_pass() {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../tests/reference");
    let (code, text) = run(&dir, false);
    assert_eq!(code, 0, "{text}");
}
