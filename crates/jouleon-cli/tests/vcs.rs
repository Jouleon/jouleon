//! End-to-end tests for `jouleon diff` and `jouleon merge` (Git support G2, #353) on copies of
//! an example project: readable changes with units, a clean merge of independent edits, and a
//! conflict that leaves OURS unchanged with exit code 1 (what Git expects of a merge driver).

use std::path::{Path, PathBuf};
use std::process::{Command, Output};

const EXAMPLE: &str = "../../examples/projects/buck-inductor.jouleon";

struct TempDir(PathBuf);

impl TempDir {
    fn new(name: &str) -> Self {
        let p = std::env::temp_dir().join(format!("jouleon-vcs-{name}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&p);
        std::fs::create_dir_all(&p).unwrap();
        TempDir(p)
    }
    fn write(&self, name: &str, text: &str) -> PathBuf {
        let p = self.0.join(name);
        std::fs::write(&p, text).unwrap();
        p
    }
}

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

fn base() -> String {
    std::fs::read_to_string(Path::new(env!("CARGO_MANIFEST_DIR")).join(EXAMPLE)).unwrap()
}

/// `text` with the single line holding `"key": old` changed to `new`.
fn edit(text: &str, key: &str, old: &str, new: &str) -> String {
    let from = format!("\"{key}\": {old}");
    assert_eq!(text.matches(&from).count(), 1, "{from}");
    text.replace(&from, &format!("\"{key}\": {new}"))
}

fn jouleon(args: &[&Path]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .args(args)
        .output()
        .unwrap()
}

#[test]
fn diff_lists_changed_values_with_units() {
    let t = TempDir::new("diff");
    let b = base();
    let old = t.write("old.jouleon", &b);
    let new = t.write("new.jouleon", &edit(&b, "t_ambient", "40.0", "55.0"));
    let out = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .arg("diff")
        .args([&old, &new])
        .output()
        .unwrap();
    assert!(out.status.success(), "{out:?}");
    let text = String::from_utf8(out.stdout).unwrap();
    assert_eq!(text.lines().count(), 1, "{text}");
    assert!(
        text.contains("t_ambient") && text.contains("40 °C") && text.contains("55 °C"),
        "{text}"
    );
    let same = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .arg("diff")
        .args([&old, &old])
        .output()
        .unwrap();
    assert_eq!(String::from_utf8(same.stdout).unwrap().trim(), "no changes");
}

#[test]
fn merge_applies_independent_edits_and_refuses_true_conflicts() {
    let t = TempDir::new("merge");
    let b = base();
    let base_p = t.write("base.jouleon", &b);
    let ours = t.write("ours.jouleon", &edit(&b, "t_ambient", "40.0", "55.0"));
    let theirs = t.write("theirs.jouleon", &edit(&b, "i_out", "20.0", "25.0"));
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_jouleon"));
    let out = cmd
        .arg("merge")
        .args([&base_p, &ours, &theirs])
        .args(["--path", "projects/buck.jouleon"])
        .output()
        .unwrap();
    assert!(out.status.success(), "{out:?}");
    let merged = std::fs::read_to_string(&ours).unwrap();
    assert!(merged.contains("\"t_ambient\": 55.0"), "{merged}");
    assert!(merged.contains("\"i_out\": 25.0"), "{merged}");

    // Both sides change the same value: exit 1, OURS untouched, the conflict on stderr.
    let ours2 = t.write("ours2.jouleon", &edit(&b, "t_ambient", "40.0", "55.0"));
    let theirs2 = t.write("theirs2.jouleon", &edit(&b, "t_ambient", "40.0", "60.0"));
    let before = std::fs::read_to_string(&ours2).unwrap();
    let out = jouleon(&[Path::new("merge"), &base_p, &ours2, &theirs2]);
    assert_eq!(out.status.code(), Some(1), "{out:?}");
    assert_eq!(std::fs::read_to_string(&ours2).unwrap(), before);
    let err = String::from_utf8(out.stderr).unwrap();
    assert!(err.contains("t_ambient"), "{err}");
}
