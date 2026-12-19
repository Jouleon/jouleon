//! End-to-end tests of `jouleon mcp --project-dir <dir>` over stdio: project resources from a
//! copy of the `jouleon-io` fixture `v3_buck.jouleon`, path traversal rejected, and a usage
//! error for a missing directory.

use std::io::{BufRead, BufReader, Write};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use serde_json::{json, Value};

/// Temp directory removed on drop.
struct TempDir(PathBuf);

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

fn fixture() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/shared/jouleon-io/data/v3_buck.jouleon")
}

/// `<tmp>/projects/buck.jouleon` plus `<tmp>/secret.jouleon` outside the project dir.
fn layout(tag: &str) -> (TempDir, PathBuf) {
    let base = std::env::temp_dir().join(format!("jouleon-cli-{tag}-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&base);
    let projects = base.join("projects");
    std::fs::create_dir_all(&projects).unwrap();
    std::fs::copy(fixture(), projects.join("buck.jouleon")).unwrap();
    std::fs::write(base.join("secret.jouleon"), "{}").unwrap();
    (TempDir(base), projects)
}

#[test]
fn project_resources_over_stdio() {
    let (_tmp, projects) = layout("stdio");
    let mut child = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .arg("mcp")
        .arg("--project-dir")
        .arg(&projects)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::inherit())
        .spawn()
        .unwrap();
    let mut stdin = child.stdin.take().unwrap();
    let mut stdout = BufReader::new(child.stdout.take().unwrap());
    let mut send = move |msg: Value| {
        writeln!(stdin, "{msg}")
            .and_then(|_| stdin.flush())
            .unwrap()
    };
    let mut recv = || {
        let mut line = String::new();
        stdout.read_line(&mut line).unwrap();
        serde_json::from_str::<Value>(&line).unwrap_or_else(|e| panic!("{e}: {line:?}"))
    };

    send(
        json!({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
        "protocolVersion":"2025-06-18","capabilities":{},
        "clientInfo":{"name":"jouleon-e2e","version":"0"}}}),
    );
    let init = recv();
    assert!(
        init["result"]["capabilities"]["resources"].is_object(),
        "{init}"
    );
    send(json!({"jsonrpc":"2.0","method":"notifications/initialized"}));

    send(json!({"jsonrpc":"2.0","id":2,"method":"resources/list"}));
    let list = recv();
    let uris: Vec<&str> = list["result"]["resources"]
        .as_array()
        .unwrap_or_else(|| panic!("{list}"))
        .iter()
        .map(|r| r["uri"].as_str().unwrap())
        .collect();
    assert!(uris.contains(&"jouleon://project/buck"), "{list}");
    assert!(uris.contains(&"jouleon://project/buck/result"), "{list}");

    send(json!({"jsonrpc":"2.0","id":3,"method":"resources/read",
        "params":{"uri":"jouleon://project/buck/result"}}));
    let read = recv();
    let text = read["result"]["contents"][0]["text"]
        .as_str()
        .unwrap_or_else(|| panic!("{read}"));
    let project: Value =
        serde_json::from_str(&std::fs::read_to_string(fixture()).unwrap()).unwrap();
    let expected =
        jouleon_ai::tools::call("evaluate_project", &json!({ "project": project })).unwrap();
    assert_eq!(serde_json::from_str::<Value>(text).unwrap(), expected);

    send(json!({"jsonrpc":"2.0","id":4,"method":"resources/read",
        "params":{"uri":"jouleon://project/../secret"}}));
    let bad = recv();
    assert_eq!(bad["error"]["code"], -32602, "{bad}");

    // Closing stdin (owned by `send`) ends the session.
    drop(send);
    let status = child.wait().unwrap();
    assert!(status.success(), "jouleon mcp exited with {status}");
}

#[test]
fn missing_project_dir_is_a_usage_error() {
    let (tmp, _) = layout("missing");
    let out = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .arg("mcp")
        .arg("--project-dir")
        .arg(tmp.0.join("does-not-exist"))
        .stdin(Stdio::null())
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&out.stderr).contains("--project-dir"));
}
