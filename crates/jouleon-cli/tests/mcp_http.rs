//! End-to-end test: runs `jouleon mcp --http` as a child process on an ephemeral port and talks
//! MCP over Streamable HTTP, as `claude mcp add --transport http` does. The HTTP client is a
//! minimal HTTP/1.0 exchange over `std::net::TcpStream` (close-delimited body, no chunking).

use std::io::{BufRead, BufReader, Read, Write};
use std::net::TcpStream;
use std::process::{Child, ChildStderr, Command, Stdio};
use std::time::Duration;

use serde_json::{json, Value};

/// Kills the server process when the test ends, also on panic.
struct Server(Child);

impl Drop for Server {
    fn drop(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
    }
}

/// Token every test server is started with (`--token`), sent by [`post`].
const TOKEN: &str = "test-token-0123456789abcdef";

/// Starts `jouleon mcp --http --port 0 --token TOKEN <extra>` and returns the process, its stderr lines
/// before the listening line, and the endpoint authority (`127.0.0.1:<port>`).
fn start(extra: &[&str]) -> (Server, Vec<String>, String) {
    start_raw(&[&["--token", TOKEN], extra].concat())
}

/// Starts `jouleon mcp --http --port 0 <args>` with JOULEON_MCP_TOKEN unset.
fn start_raw(args: &[&str]) -> (Server, Vec<String>, String) {
    let mut child = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .args(["mcp", "--http", "--port", "0"])
        .args(args)
        .env_remove("JOULEON_MCP_TOKEN")
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    let mut stderr: BufReader<ChildStderr> = BufReader::new(child.stderr.take().unwrap());
    let server = Server(child);
    let mut before = Vec::new();
    loop {
        let mut line = String::new();
        assert!(
            stderr.read_line(&mut line).unwrap() > 0,
            "server exited before listening; stderr: {before:?}"
        );
        if let Some(url) = line
            .trim()
            .strip_prefix("jouleon MCP server listening on http://")
        {
            let authority = url.strip_suffix("/mcp").unwrap().to_string();
            return (server, before, authority);
        }
        before.push(line);
    }
}

/// POSTs one JSON-RPC message to `/mcp` with [`TOKEN`]; returns (status, session id,
/// JSON-RPC message).
fn post(authority: &str, session: Option<&str>, msg: &Value) -> (u16, Option<String>, Value) {
    post_with(authority, Some(TOKEN), session, msg)
}

/// [`post`] with the given token (`None`: no `Authorization` header).
fn post_with(
    authority: &str,
    token: Option<&str>,
    session: Option<&str>,
    msg: &Value,
) -> (u16, Option<String>, Value) {
    let mut stream = TcpStream::connect(authority).unwrap();
    stream
        .set_read_timeout(Some(Duration::from_secs(10)))
        .unwrap();
    let body = msg.to_string();
    let mut req = format!(
        "POST /mcp HTTP/1.0\r\nHost: {authority}\r\n\
         Accept: application/json, text/event-stream\r\n\
         Content-Type: application/json\r\nContent-Length: {}\r\n",
        body.len()
    );
    if let Some(t) = token {
        req.push_str(&format!("Authorization: Bearer {t}\r\n"));
    }
    if let Some(id) = session {
        req.push_str(&format!(
            "Mcp-Session-Id: {id}\r\nMcp-Protocol-Version: 2025-06-18\r\n"
        ));
    }
    req.push_str("\r\n");
    req.push_str(&body);
    stream.write_all(req.as_bytes()).unwrap();

    // Read until a JSON-RPC response with an id arrives (SSE) or the server closes (JSON).
    let mut raw = Vec::new();
    let mut buf = [0u8; 4096];
    let message = loop {
        let n = stream.read(&mut buf).unwrap();
        raw.extend_from_slice(&buf[..n]);
        let text = String::from_utf8_lossy(&raw);
        let body = text.split_once("\r\n\r\n").map(|(_, b)| b).unwrap_or("");
        let found = body
            .lines()
            .filter_map(|l| l.strip_prefix("data:"))
            .filter_map(|d| serde_json::from_str::<Value>(d.trim()).ok())
            .find(|m| m.get("id").is_some());
        if let Some(m) = found {
            break m;
        }
        if n == 0 {
            break serde_json::from_str(body).unwrap_or(Value::Null);
        }
    };
    let text = String::from_utf8_lossy(&raw);
    let (head, _) = text.split_once("\r\n\r\n").unwrap();
    let status: u16 = head.split(' ').nth(1).unwrap().parse().unwrap();
    let session = head.lines().find_map(|l| {
        let (k, v) = l.split_once(':')?;
        k.eq_ignore_ascii_case("mcp-session-id")
            .then(|| v.trim().to_string())
    });
    (status, session, message)
}

#[test]
fn mcp_over_http() {
    let (_server, before, authority) = start(&[]);
    assert!(authority.starts_with("127.0.0.1:"), "{authority}");
    assert!(before.is_empty(), "unexpected stderr: {before:?}");

    let (status, session, init) = post(
        &authority,
        None,
        &json!({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":"2025-06-18","capabilities":{},
            "clientInfo":{"name":"jouleon-e2e","version":"0"}}}),
    );
    assert_eq!(status, 200, "{init}");
    assert_eq!(init["result"]["serverInfo"]["name"], "jouleon", "{init}");
    let session = session.expect("no Mcp-Session-Id");

    let (status, _, _) = post(
        &authority,
        Some(&session),
        &json!({"jsonrpc":"2.0","method":"notifications/initialized"}),
    );
    assert_eq!(status, 202);

    let (status, _, list) = post(
        &authority,
        Some(&session),
        &json!({"jsonrpc":"2.0","id":2,"method":"tools/list"}),
    );
    assert_eq!(status, 200, "{list}");
    let names: Vec<&str> = list["result"]["tools"]
        .as_array()
        .unwrap_or_else(|| panic!("{list}"))
        .iter()
        .map(|t| t["name"].as_str().unwrap())
        .collect();
    let expected: Vec<&str> = jouleon_ai::tools::specs().iter().map(|t| t.name).collect();
    assert_eq!(names, expected);
}

#[test]
fn non_loopback_bind_warns() {
    let (_server, before, authority) = start(&["--bind", "0.0.0.0"]);
    assert!(authority.starts_with("0.0.0.0:"), "{authority}");
    assert!(
        before.iter().any(|l| l.starts_with("warning:")),
        "no warning on stderr: {before:?}"
    );
}

fn initialize() -> Value {
    json!({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
        "protocolVersion":"2025-06-18","capabilities":{},
        "clientInfo":{"name":"jouleon-e2e","version":"0"}}})
}

#[test]
fn requests_without_the_token_are_refused() {
    let (_server, _, authority) = start(&[]);
    assert_eq!(post_with(&authority, None, None, &initialize()).0, 401);
    assert_eq!(
        post_with(
            &authority,
            Some("wrong-token-0123456789"),
            None,
            &initialize()
        )
        .0,
        401
    );
    assert_eq!(post(&authority, None, &initialize()).0, 200);
}

#[test]
fn default_start_prints_a_new_token() {
    let (_server, before, authority) = start_raw(&[]);
    let token = before
        .iter()
        .find_map(|l| l.trim().rsplit_once("): ").map(|(_, t)| t.to_string()))
        .unwrap_or_else(|| panic!("no token on stderr: {before:?}"));
    assert_eq!(token.len(), 64, "{token}");
    assert_eq!(post_with(&authority, None, None, &initialize()).0, 401);
    assert_eq!(
        post_with(&authority, Some(&token), None, &initialize()).0,
        200
    );
}

#[test]
fn no_token_only_on_loopback() {
    let (_server, _, authority) = start_raw(&["--no-token"]);
    assert_eq!(post_with(&authority, None, None, &initialize()).0, 200);
    let out = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .args(["mcp", "--http", "--no-token", "--bind", "0.0.0.0"])
        .stdin(Stdio::null())
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(2));
    let out = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .args(["mcp", "--http", "--token", "short"])
        .stdin(Stdio::null())
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(2));
}

#[test]
fn port_without_http_is_a_usage_error() {
    let out = Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .args(["mcp", "--port", "8765"])
        .stdin(Stdio::null())
        .output()
        .unwrap();
    assert_eq!(out.status.code(), Some(2));
}

#[test]
fn project_dir_over_http() {
    let base = std::env::temp_dir().join(format!("jouleon-cli-http-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&base);
    std::fs::create_dir_all(&base).unwrap();
    let fixture = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("tests/shared/jouleon-io/data/v3_buck.jouleon");
    std::fs::copy(&fixture, base.join("buck.jouleon")).unwrap();
    let dir = base.to_str().unwrap().to_string();
    let (_server, _, authority) = start(&["--project-dir", &dir]);

    let (_, session, _) = post(
        &authority,
        None,
        &json!({"jsonrpc":"2.0","id":1,"method":"initialize","params":{
            "protocolVersion":"2025-06-18","capabilities":{},
            "clientInfo":{"name":"jouleon-e2e","version":"0"}}}),
    );
    let session = session.expect("no Mcp-Session-Id");
    post(
        &authority,
        Some(&session),
        &json!({"jsonrpc":"2.0","method":"notifications/initialized"}),
    );
    let (status, _, read) = post(
        &authority,
        Some(&session),
        &json!({"jsonrpc":"2.0","id":2,"method":"resources/read",
                "params":{"uri":"jouleon://project/buck"}}),
    );
    let _ = std::fs::remove_dir_all(&base);
    assert_eq!(status, 200, "{read}");
    assert_eq!(
        read["result"]["contents"][0]["text"].as_str(),
        Some(std::fs::read_to_string(&fixture).unwrap().as_str()),
        "{read}"
    );
}
