//! `jouleon assistant`: the built-in assistant on the terminal (REPL on stdin) or as an eval over
//! the example prompts. The loop, the tools and the number guard live in
//! `jouleon_ai::assistant`; this module only picks the backend and prints events.
//!
//! Backends come from `jouleon-llm` behind the CLI features `local` (llama.cpp, GGUF file) and
//! `cloud` (opt-in, needs `--i-consent-to-cloud` and `ANTHROPIC_API_KEY`). The default build has
//! neither and reports how to enable them.

use std::io::{BufRead, Write};
use std::path::PathBuf;

use clap::{Args, ValueEnum};
use jouleon_ai::assistant::{eval, Assistant, AssistantConfig, AssistantEvent, Language, ToolSet};
use jouleon_ai::LlmBackend;

/// Arguments of `jouleon assistant`.
#[derive(Args, Debug)]
pub struct AssistantArgs {
    /// Local GGUF model file (llama.cpp; needs a jouleon built with `--features local`).
    #[arg(long, conflicts_with = "cloud")]
    model: Option<PathBuf>,
    /// Use the cloud model. Sends your messages and the tool results to the provider; needs
    /// `--i-consent-to-cloud`, the environment variable ANTHROPIC_API_KEY and a jouleon built
    /// with `--features cloud`.
    #[arg(long)]
    cloud: bool,
    /// Explicit consent that `--cloud` sends data off this device.
    #[arg(long)]
    i_consent_to_cloud: bool,
    /// Context window of the local model in tokens (default: the backend's).
    #[arg(long)]
    n_ctx: Option<u32>,
    /// Run the example prompts and print the score instead of starting a chat. Exit code 0 if
    /// every prompt passes, 1 otherwise.
    #[arg(long)]
    eval: bool,
    /// Prompts file for `--eval` (default: the built-in tests/assistant/prompts.json).
    #[arg(long, requires = "eval")]
    prompts: Option<PathBuf>,
    /// Print the `--eval` report as JSON.
    #[arg(long, requires = "eval")]
    json: bool,
    /// Language of the system prompt and the answers: en or de (default en). With `--eval` the
    /// default is each prompt's own language; `--lang` then forces one language for all prompts.
    #[arg(long)]
    lang: Option<String>,
    /// Tools offered to the model (default: compact for a local model, full for the cloud).
    #[arg(long, value_enum)]
    tools: Option<ToolsArg>,
    /// A `.jouleon` project file the assistant works on (like the project open in the app):
    /// evaluate_project / validate_project use it when the model leaves out the project, and
    /// its summary goes into the system prompt. Not with `--eval`.
    #[arg(long, conflicts_with = "eval")]
    project: Option<PathBuf>,
    /// Maximum model turns per message (count, >= 1).
    #[arg(long, default_value_t = jouleon_ai::assistant::DEFAULT_MAX_STEPS)]
    max_steps: usize,
}

/// `--tools` values.
#[derive(Clone, Copy, Debug, ValueEnum)]
enum ToolsArg {
    /// All tools with full schemas.
    Full,
    /// The compact subset for small local models.
    Compact,
}

/// Runs `jouleon assistant`; returns the exit code (0 ok, 1 eval failure or backend error,
/// 2 usage error).
pub fn run(args: &AssistantArgs) -> u8 {
    let forced_language = match args.lang.as_deref() {
        None => None,
        Some(code) => match Language::from_code(code) {
            Some(l) => Some(l),
            None => {
                eprintln!("error: --lang must be en or de, got {code}");
                return 2;
            }
        },
    };
    let language = forced_language.unwrap_or(Language::English);
    if args.max_steps == 0 {
        eprintln!("error: --max-steps must be at least 1");
        return 2;
    }
    let prompts = if args.eval {
        let loaded = match &args.prompts {
            None => eval::builtin_prompts(),
            Some(p) => std::fs::read_to_string(p)
                .map_err(|e| format!("cannot read {}: {e}", p.display()))
                .and_then(|t| eval::parse_prompts(&t)),
        };
        match loaded {
            Ok(p) => p,
            Err(e) => {
                eprintln!("error: prompts: {e}");
                return 2;
            }
        }
    } else {
        Vec::new()
    };
    let project = match args.project.as_deref().map(load_project).transpose() {
        Ok(p) => p,
        Err(e) => {
            eprintln!("error: {e}");
            return 2;
        }
    };
    let backend = match backend(args) {
        Ok(b) => b,
        Err((code, msg)) => {
            eprintln!("error: {msg}");
            return code;
        }
    };
    let mut config = if backend.is_local() {
        AssistantConfig::local(language)
    } else {
        AssistantConfig::cloud(language)
    };
    match args.tools {
        Some(ToolsArg::Full) => config.tool_set = ToolSet::Full,
        Some(ToolsArg::Compact) => config.tool_set = ToolSet::Compact,
        None => {}
    }
    config.max_steps = args.max_steps;
    let mut assistant = Assistant::new(backend, config);
    if let Err(e) = assistant.set_project(project) {
        eprintln!("error: --project: {e}");
        return 2;
    }
    if args.eval {
        let mut stderr = std::io::stderr();
        let report = eval::run_in(&mut assistant, &prompts, forced_language, &mut |id, e| {
            print_progress(&mut stderr, id, &e);
            true
        });
        if args.json {
            println!("{:#}", report.to_json());
        } else {
            print!("{}", report.to_text());
        }
        return if report.all_passed() { 0 } else { 1 };
    }
    let stdin = std::io::stdin();
    repl(
        &mut assistant,
        stdin.lock(),
        &mut std::io::stdout(),
        &mut std::io::stderr(),
    )
}

/// Reads a `.jouleon` file as the JSON object the assistant gets as its open project. The
/// project itself is checked by the tools when the model calls them.
fn load_project(path: &std::path::Path) -> Result<serde_json::Value, String> {
    let text = std::fs::read_to_string(path)
        .map_err(|e| format!("cannot read project {}: {e}", path.display()))?;
    match serde_json::from_str(&text) {
        Ok(v @ serde_json::Value::Object(_)) => Ok(v),
        Ok(_) => Err(format!("project {}: not a JSON object", path.display())),
        Err(e) => Err(format!("project {}: invalid JSON: {e}", path.display())),
    }
}

/// The backend for the arguments, or (exit code, message).
fn backend(args: &AssistantArgs) -> Result<Box<dyn LlmBackend>, (u8, String)> {
    if let Some(model) = &args.model {
        return local_backend(model, args.n_ctx);
    }
    if args.cloud {
        if !args.i_consent_to_cloud {
            return Err((
                2,
                "--cloud sends your messages and the tool results to the cloud provider; \
                 add --i-consent-to-cloud to confirm"
                    .into(),
            ));
        }
        return cloud_backend();
    }
    Err((
        2,
        "choose a backend: --model <file.gguf> (local, feature `local`) or \
         --cloud --i-consent-to-cloud (feature `cloud`)"
            .into(),
    ))
}

#[cfg(feature = "local")]
fn local_backend(
    model: &std::path::Path,
    n_ctx: Option<u32>,
) -> Result<Box<dyn LlmBackend>, (u8, String)> {
    use jouleon_llm::local::{LocalBackend, LocalOptions};
    let mut options = LocalOptions::default();
    if let Some(n) = n_ctx {
        options.n_ctx = n;
    }
    LocalBackend::load(model, options)
        .map(|b| Box::new(b) as Box<dyn LlmBackend>)
        .map_err(|e| (1, format!("local model {}: {e}", model.display())))
}

#[cfg(not(feature = "local"))]
fn local_backend(
    _model: &std::path::Path,
    _n_ctx: Option<u32>,
) -> Result<Box<dyn LlmBackend>, (u8, String)> {
    Err((
        2,
        "this jouleon was built without local models; rebuild with \
         `cargo build -p jouleon-cli --release --features local` (needs cmake and a C++ compiler)"
            .into(),
    ))
}

#[cfg(feature = "cloud")]
fn cloud_backend() -> Result<Box<dyn LlmBackend>, (u8, String)> {
    use jouleon_llm::cloud::{CloudBackend, CloudConsent, CloudOptions};
    let api_key = std::env::var("ANTHROPIC_API_KEY")
        .ok()
        .filter(|k| !k.trim().is_empty())
        .ok_or((
            2,
            "--cloud needs the environment variable ANTHROPIC_API_KEY".to_string(),
        ))?;
    // The user gave --i-consent-to-cloud on the command line (checked by the caller).
    let options = CloudOptions {
        api_key,
        ..CloudOptions::default()
    };
    CloudBackend::new(CloudConsent::UserOptedIn, options)
        .map(|b| Box::new(b) as Box<dyn LlmBackend>)
        .map_err(|e| (1, format!("cloud backend: {e}")))
}

#[cfg(not(feature = "cloud"))]
fn cloud_backend() -> Result<Box<dyn LlmBackend>, (u8, String)> {
    Err((
        2,
        "this jouleon was built without the cloud backend; rebuild with \
         `cargo build -p jouleon-cli --release --features cloud`"
            .into(),
    ))
}

/// One line on stderr per tool call of the eval.
fn print_progress(err: &mut dyn Write, id: &str, e: &AssistantEvent) {
    match e {
        AssistantEvent::ToolCallStarted { name, .. } => {
            let _ = writeln!(err, "[{id}] calling {name}");
        }
        AssistantEvent::ToolCallFinished {
            name,
            result: Err(msg),
            ..
        } => {
            let _ = writeln!(err, "[{id}] {name} failed: {msg}");
        }
        AssistantEvent::Retry { reason } => {
            let _ = writeln!(err, "[{id}] discarded: {reason}");
        }
        AssistantEvent::Error(e) => {
            let _ = writeln!(err, "[{id}] no answer: {e}");
        }
        _ => {}
    }
}

/// Chat loop: one line per message; `/reset` clears the conversation, `/quit` or end of input
/// stops. Answer text goes to `out` as it streams, tool calls and unverified numbers to `err`.
/// Returns the exit code (0).
fn repl(
    assistant: &mut Assistant,
    input: impl BufRead,
    out: &mut dyn Write,
    err: &mut dyn Write,
) -> u8 {
    let _ = writeln!(
        err,
        "Jouleon assistant ({}{}), {} tools. /reset clears the conversation, /quit ends.",
        assistant.backend_name(),
        if assistant.is_local() {
            ""
        } else {
            ", data leaves this device"
        },
        assistant.tool_specs().len()
    );
    for line in input.lines() {
        let Ok(line) = line else { break };
        let text = line.trim();
        match text {
            "" => continue,
            "/quit" | "/exit" => break,
            "/reset" => {
                assistant.reset();
                let _ = writeln!(err, "(conversation cleared)");
                continue;
            }
            _ => {}
        }
        let _ = assistant.run_turn(text, &mut |e| {
            match e {
                AssistantEvent::Token(t) => {
                    let _ = write!(out, "{t}");
                    let _ = out.flush();
                }
                AssistantEvent::ToolCallStarted {
                    name, arguments, ..
                } => {
                    let _ = writeln!(err, "[tool {name} {arguments}]");
                }
                AssistantEvent::ToolCallFinished {
                    name,
                    result: Err(msg),
                    ..
                } => {
                    let _ = writeln!(err, "[tool {name} failed: {msg}]");
                }
                AssistantEvent::ToolCallFinished { .. } => {}
                AssistantEvent::Answer {
                    unverified_numbers, ..
                } => {
                    let _ = writeln!(out);
                    if !unverified_numbers.is_empty() {
                        let list: Vec<&str> =
                            unverified_numbers.iter().map(|u| u.text.as_str()).collect();
                        let _ = writeln!(
                            err,
                            "[unverified: {} (not found in any tool result or your message)]",
                            list.join("; ")
                        );
                    }
                }
                AssistantEvent::Retry { reason } => {
                    let _ = writeln!(out);
                    let _ = writeln!(err, "[discarded: {reason}; asking the model again]");
                }
                AssistantEvent::Error(e) => {
                    let _ = writeln!(out);
                    let _ = writeln!(err, "error: {e}");
                }
            }
            true
        });
    }
    0
}

#[cfg(test)]
mod tests {
    use super::*;
    use clap::Parser;
    use jouleon_ai::assistant::{ScriptedBackend, ScriptedTurn};
    use serde_json::json;

    #[derive(Parser)]
    struct Wrap {
        #[command(flatten)]
        args: AssistantArgs,
    }

    fn parse(argv: &[&str]) -> AssistantArgs {
        let mut v = vec!["assistant"];
        v.extend_from_slice(argv);
        Wrap::try_parse_from(v).unwrap().args
    }

    #[test]
    fn usage_errors_exit_2() {
        assert_eq!(run(&parse(&[])), 2);
        assert_eq!(run(&parse(&["--cloud"])), 2);
        assert_eq!(run(&parse(&["--lang", "fr", "--cloud"])), 2);
        assert_eq!(run(&parse(&["--max-steps", "0", "--cloud"])), 2);
        assert!(Wrap::try_parse_from(["a", "--model", "m.gguf", "--cloud"]).is_err());
        assert!(Wrap::try_parse_from(["a", "--json"]).is_err());
        assert!(Wrap::try_parse_from(["a", "--eval", "--project", "p.jouleon"]).is_err());
        assert_eq!(
            run(&parse(&["--cloud", "--project", "/nonexistent/p.jouleon"])),
            2
        );
    }

    #[test]
    fn project_file_is_read_as_a_json_object() {
        let dir = std::env::temp_dir().join(format!("jouleon-cli-project-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let ok = dir.join("ok.jouleon");
        std::fs::write(&ok, r#"{"format_version": 6, "name": "x"}"#).unwrap();
        assert_eq!(load_project(&ok).unwrap()["name"], "x");
        let arr = dir.join("arr.jouleon");
        std::fs::write(&arr, "[1]").unwrap();
        assert!(load_project(&arr)
            .unwrap_err()
            .contains("not a JSON object"));
        let bad = dir.join("bad.jouleon");
        std::fs::write(&bad, "{").unwrap();
        assert!(load_project(&bad).unwrap_err().contains("invalid JSON"));
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[cfg(not(feature = "local"))]
    #[test]
    fn local_model_without_the_feature_is_a_usage_error() {
        let e = backend(&parse(&["--model", "m.gguf"])).err().unwrap();
        assert_eq!(e.0, 2);
        assert!(e.1.contains("--features local"));
    }

    #[cfg(not(feature = "cloud"))]
    #[test]
    fn cloud_without_the_feature_is_a_usage_error() {
        let e = backend(&parse(&["--cloud", "--i-consent-to-cloud"]))
            .err()
            .unwrap();
        assert_eq!(e.0, 2);
        assert!(e.1.contains("--features cloud"));
    }

    #[test]
    fn repl_streams_answers_and_marks_unverified_numbers() {
        let backend = ScriptedBackend::new(vec![
            ScriptedTurn::call("list_components", json!({})),
            ScriptedTurn::text("There are 42 parts."),
            ScriptedTurn::text("Hello again."),
        ]);
        let mut a = Assistant::new(Box::new(backend), AssistantConfig::default());
        let (mut out, mut err) = (Vec::new(), Vec::new());
        let input = "how many parts?\n\n/reset\nhi\n/quit\nnot read\n".as_bytes();
        assert_eq!(repl(&mut a, input, &mut out, &mut err), 0);
        let (out, err) = (
            String::from_utf8(out).unwrap(),
            String::from_utf8(err).unwrap(),
        );
        assert_eq!(out, "There are 42 parts.\nHello again.\n");
        assert!(err.contains("[tool list_components {}]"), "{err}");
        assert!(err.contains("[unverified: 42 "), "{err}");
        assert!(err.contains("(conversation cleared)"));
        // /reset left only the second exchange.
        assert_eq!(a.messages().len(), 3);
    }
}
