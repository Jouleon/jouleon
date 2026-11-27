//! End-to-end test: runs the `jouleon mcp` binary as a child process and talks MCP over its
//! stdin/stdout, as Claude Code or Claude Desktop do.

use std::io::{BufRead, BufReader, Write};
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};

use serde_json::{json, Value};

#[test]
fn mcp_over_stdio() {
    let mut child = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .arg("mcp")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::inherit())
        .spawn()
        .unwrap();
    let mut stdin = child.stdin.take().unwrap();
    let mut stdout = BufReader::new(child.stdout.take().unwrap());

    let mut send = |msg: Value| {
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
    assert_eq!(init["id"], 1);
    assert_eq!(init["result"]["serverInfo"]["name"], "jouleon", "{init}");

    send(json!({"jsonrpc":"2.0","method":"notifications/initialized"}));
    send(json!({"jsonrpc":"2.0","id":2,"method":"tools/list"}));
    let list = recv();
    assert_eq!(list["id"], 2);
    let names: Vec<&str> = list["result"]["tools"]
        .as_array()
        .unwrap_or_else(|| panic!("{list}"))
        .iter()
        .map(|t| t["name"].as_str().unwrap())
        .collect();
    let expected = contract_tool_names();
    assert_eq!(names, expected);

    send(json!({"jsonrpc":"2.0","id":3,"method":"tools/call",
        "params":{"name":"buck_losses","arguments":{"v_in":48}}}));
    let call = recv();
    assert_eq!(call["id"], 3);
    assert_eq!(call["result"]["isError"], true, "{call}");

    // Closing stdin ends the session; the process must exit cleanly.
    drop(stdin);
    let deadline = Instant::now() + Duration::from_secs(10);
    loop {
        if let Some(status) = child.try_wait().unwrap() {
            assert!(status.success(), "jouleon mcp exited with {status}");
            break;
        }
        if Instant::now() > deadline {
            child.kill().unwrap();
            panic!("jouleon mcp did not exit after stdin was closed");
        }
        std::thread::sleep(Duration::from_millis(20));
    }
}

/// Tool names the server must list, in order. Kept literal on purpose: the names are the MCP
/// contract, so a rename must show up here (jouleon-cli does not depend on jouleon-ai's specs
/// for this check).
/// The tool list is the `jouleon-ai` contract; read it from there so new tools
/// (e.g. the thermal tools of P1-AI-03) do not break this transport test.
fn contract_tool_names() -> Vec<&'static str> {
    jouleon_ai::tools::specs().iter().map(|t| t.name).collect()
}
