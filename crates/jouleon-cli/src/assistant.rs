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
use jouleon_ai::assistant::{
    eval, eval_app, Assistant, AssistantConfig, AssistantEvent, Language, ToolSet,
};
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
    /// every prompt passes (with `--runs`: in more than half of its runs), 1 otherwise.
    #[arg(long)]
    eval: bool,
    /// Prompts file for `--eval` (default: the built-in set, see `--prompt-set`). A prompt's
    /// `project_file` is read relative to the file's folder.
    #[arg(long, requires = "eval", conflicts_with = "prompt_set")]
    prompts: Option<PathBuf>,
    /// Built-in prompts for `--eval`: v1 (crates/jouleon-ai/tests/assistant/prompts.json, default), v2 (the 2.0
    /// tools, each with its project open), all (v1 and v2) or app (the assistant operates an
    /// app without a window; the project at the end is compared, not the answer).
    #[arg(long, value_enum, requires = "eval")]
    prompt_set: Option<PromptSetArg>,
    /// Runs of every `--eval` prompt (count, >= 1), with the sampler seeds `--seed` + 0, 1, ...
    /// A prompt passes when more than half of its runs pass every check.
    #[arg(long, default_value_t = 1, requires = "eval",
          value_parser = clap::value_parser!(u32).range(1..))]
    runs: u32,
    /// Seed of the model's random sampler (decimal or 0x hex); with `--eval` the base seed of
    /// the runs. Default: the eval base seed 0x4A4F554C (the local backend's own default).
    #[arg(long, value_parser = parse_seed)]
    seed: Option<u32>,
    /// Write the `--eval` report of all runs as JSON to this file, rewritten after every run (with
    /// `--prompt-set app` once at the end).
    #[arg(long, requires = "eval")]
    out: Option<PathBuf>,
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

/// `--prompt-set` values.
#[derive(Clone, Copy, Debug, PartialEq, Eq, ValueEnum)]
enum PromptSetArg {
    /// The example prompts of the Phase 6 milestone (crates/jouleon-ai/tests/assistant/prompts.json).
    V1,
    /// The 2.0 tool prompts (optimizer, inductor design, drive cycle) with their projects.
    V2,
    /// v1 followed by v2.
    All,
    /// The app actions (crates/jouleon-ai/tests/assistant/prompts_app.json).
    App,
}

/// Parses a `--seed`: decimal, or hexadecimal with a `0x` prefix.
fn parse_seed(s: &str) -> Result<u32, String> {
    let t = s.trim();
    let parsed = match t.strip_prefix("0x").or_else(|| t.strip_prefix("0X")) {
        Some(hex) => u32::from_str_radix(hex, 16),
        None => t.parse::<u32>(),
    };
    parsed.map_err(|e| format!("seed must be a 32-bit unsigned integer (decimal or 0x hex): {e}"))
}

/// The `--eval` prompts: a file (its `project_file`s relative to its folder) or a built-in
/// set.
fn eval_prompts(
    file: Option<&std::path::Path>,
    set: Option<PromptSetArg>,
) -> Result<Vec<eval::EvalPrompt>, String> {
    if let Some(path) = file {
        let text = std::fs::read_to_string(path)
            .map_err(|e| format!("cannot read {}: {e}", path.display()))?;
        let dir = path.parent().unwrap_or(std::path::Path::new("."));
        return eval::parse_prompts_with_projects(&text, &mut |name| load_project(&dir.join(name)));
    }
    match set.unwrap_or(PromptSetArg::V1) {
        PromptSetArg::V1 => eval::builtin_prompts(),
        PromptSetArg::V2 => eval::builtin_prompts_v2(),
        PromptSetArg::All => {
            let mut all = eval::builtin_prompts()?;
            all.extend(eval::builtin_prompts_v2()?);
            Ok(all)
        }
        // Another kind of prompt with its own runner (`run_app_eval`).
        PromptSetArg::App => Ok(Vec::new()),
    }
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
        match eval_prompts(args.prompts.as_deref(), args.prompt_set) {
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
    if args.prompt_set == Some(PromptSetArg::App) {
        return run_app_eval(&mut assistant, args);
    }
    if args.eval {
        return run_eval(&mut assistant, &prompts, forced_language, args);
    }
    if args.seed.is_some() {
        assistant.set_seed(args.seed);
    }
    let stdin = std::io::stdin();
    repl(
        &mut assistant,
        stdin.lock(),
        &mut std::io::stdout(),
        &mut std::io::stderr(),
    )
}

/// The `--eval` runs: one per seed `--seed` + 0, 1, ..., progress on stderr, the report on
/// stdout (a single run as before, several runs as the per-prompt summary) and, with `--out`,
/// the JSON of all runs in that file after every run. Returns the exit code: 0 if every prompt
/// passed by majority, 1 otherwise, 2 if `--out` could not be written.
fn run_eval(
    assistant: &mut Assistant,
    prompts: &[eval::EvalPrompt],
    language: Option<Language>,
    args: &AssistantArgs,
) -> u8 {
    let base = args.seed.unwrap_or(jouleon_ai::DEFAULT_SEED);
    let seeds: Vec<u32> = (0..args.runs).map(|i| base.wrapping_add(i)).collect();
    let runs = seeds.len();
    let mut stderr = std::io::stderr();
    let mut out_failed = false;
    let report = eval::run_repeated_with(
        assistant,
        prompts,
        language,
        &seeds,
        &mut |id, e| {
            print_progress(&mut stderr, id, &e);
            true
        },
        &mut |report| {
            let done = report.runs.len();
            if let (Some(run), Some(seed)) = (report.runs.last(), report.seeds.last()) {
                eprintln!(
                    "run {done}/{runs} (seed {seed}): {} of {} prompts passed, score {:.1} %",
                    run.results.iter().filter(|r| r.passed()).count(),
                    run.results.len(),
                    100.0 * run.score()
                );
            }
            if let Some(path) = &args.out {
                if let Err(e) = std::fs::write(
                    path,
                    format!(
                        "{:#}
",
                        report.to_json()
                    ),
                ) {
                    eprintln!("error: cannot write {}: {e}", path.display());
                    out_failed = true;
                }
            }
        },
    );
    match (report.runs.as_slice(), args.json) {
        ([single], true) => println!("{:#}", single.to_json()),
        ([single], false) => print!("{}", single.to_text()),
        (_, true) => println!("{:#}", report.to_json()),
        (_, false) => print!("{}", report.to_text()),
    }
    if out_failed {
        2
    } else if report.all_passed_majority() {
        0
    } else {
        1
    }
}

/// The `--prompt-set app` runs: the app actions, scored by the project at the end. Seeds,
/// output and exit code as in [`run_eval`]; every prompt runs in its own language.
fn run_app_eval(assistant: &mut Assistant, args: &AssistantArgs) -> u8 {
    let prompts = match eval_app::app_prompts() {
        Ok(p) => p,
        Err(e) => {
            eprintln!("error: prompts: {e}");
            return 2;
        }
    };
    let base = args.seed.unwrap_or(jouleon_ai::DEFAULT_SEED);
    let seeds: Vec<u32> = (0..args.runs).map(|i| base.wrapping_add(i)).collect();
    let report = eval_app::run_app(assistant, &prompts, &seeds, &mut |id, run| {
        let mark = if run.passed() { "ok" } else { "FAIL" };
        eprintln!(
            "{mark} {id} (seed {}, {:.0} s): [{}] {}",
            run.seed,
            run.elapsed_s,
            run.tools_called.join(", "),
            run.problems.join("; ")
        );
    });
    if args.json {
        println!("{:#}", report.to_json());
    } else {
        print!("{}", report.to_text());
    }
    if let Some(path) = &args.out {
        if let Err(e) = std::fs::write(path, format!("{:#}\n", report.to_json())) {
            eprintln!("error: cannot write {}: {e}", path.display());
            return 2;
        }
    }
    u8::from(report.passed() != report.results.len())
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
    fn eval_flags_are_checked() {
        assert_eq!(parse_seed("0x4A4F554C"), Ok(0x4A4F_554C));
        assert_eq!(parse_seed("1246713164"), Ok(0x4A4F_554C));
        assert_eq!(parse_seed("0"), Ok(0));
        assert!(parse_seed("-1").is_err());
        assert!(parse_seed("0x1_0000_0000").is_err());
        assert!(parse_seed("4294967296").is_err());
        let a = parse(&[
            "--eval",
            "--runs",
            "3",
            "--seed",
            "0x10",
            "--prompt-set",
            "v2",
        ]);
        assert_eq!(
            (a.runs, a.seed, a.prompt_set),
            (3, Some(16), Some(PromptSetArg::V2))
        );
        assert_eq!(parse(&["--eval"]).runs, 1);
        for bad in [
            &["a", "--eval", "--runs", "0"][..],
            &["a", "--runs", "2"],
            &["a", "--out", "r.json"],
            &["a", "--prompt-set", "v1"],
            &["a", "--eval", "--prompt-set", "v3"],
            &["a", "--eval", "--prompts", "p.json", "--prompt-set", "v2"],
        ] {
            assert!(Wrap::try_parse_from(bad).is_err(), "{bad:?}");
        }
        // The seed also applies to the chat.
        assert!(Wrap::try_parse_from(["a", "--seed", "7", "--cloud"]).is_ok());
    }

    #[test]
    fn prompt_sets_and_project_files() {
        assert_eq!(eval_prompts(None, None).unwrap().len(), 8);
        let v2 = eval_prompts(None, Some(PromptSetArg::V2)).unwrap();
        assert_eq!(v2.len(), 3);
        assert!(v2[0].project.is_some() && v2[1].project.is_none() && v2[2].project.is_some());
        assert_eq!(
            eval_prompts(None, Some(PromptSetArg::All)).unwrap().len(),
            11
        );
        // A prompts file reads its project_file relative to its folder.
        let dir = std::env::temp_dir().join(format!("jouleon-cli-prompts-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        std::fs::write(
            dir.join("proj.jouleon"),
            r#"{"format_version": 6, "name": "p"}"#,
        )
        .unwrap();
        let file = dir.join("prompts.json");
        std::fs::write(
            &file,
            r#"{"version": 1, "prompts": [
                {"id": "a", "language": "en", "prompt": "?", "expected_calls": [],
                 "project_file": "proj.jouleon"},
                {"id": "b", "language": "en", "prompt": "?", "expected_calls": []}]}"#,
        )
        .unwrap();
        let ps = eval_prompts(Some(&file), None).unwrap();
        assert_eq!(ps[0].project.as_ref().unwrap()["name"], "p");
        assert!(ps[1].project.is_none());
        std::fs::write(
            &file,
            r#"{"version": 1, "prompts": [{"id": "a", "language": "en", "prompt": "?",
                "expected_calls": [], "project_file": "missing.jouleon"}]}"#,
        )
        .unwrap();
        assert!(eval_prompts(Some(&file), None)
            .unwrap_err()
            .contains("missing.jouleon"));
        std::fs::remove_dir_all(&dir).unwrap();
    }

    /// An answer quoting the first non-integer number of the last tool result.
    fn quoting_answer(messages: &[jouleon_ai::ChatMessage]) -> jouleon_ai::ModelTurn {
        fn first_fraction(v: &serde_json::Value) -> Option<String> {
            match v {
                serde_json::Value::Number(n) => n
                    .as_f64()
                    .filter(|x| x.fract() != 0.0)
                    .map(|_| n.to_string()),
                serde_json::Value::Array(a) => a.iter().find_map(first_fraction),
                serde_json::Value::Object(o) => o.values().find_map(first_fraction),
                _ => None,
            }
        }
        let last = messages.last().unwrap();
        let v: serde_json::Value = serde_json::from_str(&last.content).unwrap();
        jouleon_ai::ModelTurn {
            text: format!("Z_th is {} K/W.", first_fraction(&v).unwrap()),
            ..jouleon_ai::ModelTurn::default()
        }
    }

    #[test]
    fn eval_runs_every_seed_writes_the_report_and_passes_by_majority() {
        let zth: Vec<eval::EvalPrompt> = eval::builtin_prompts()
            .unwrap()
            .into_iter()
            .filter(|p| p.id == "zth")
            .collect();
        let call = || {
            ScriptedTurn::call(
                "thermal_impedance",
                zth[0].example_calls[0].arguments.clone(),
            )
        };
        let script = vec![
            call(),
            ScriptedTurn::dynamic(quoting_answer),
            // Run 2 calls the wrong tool.
            ScriptedTurn::call("list_components", json!({})),
            ScriptedTurn::dynamic(quoting_answer),
            call(),
            ScriptedTurn::dynamic(quoting_answer),
        ];
        let backend = ScriptedBackend::new(script);
        let log = backend.log();
        let mut a = Assistant::new(Box::new(backend), AssistantConfig::default());
        let dir = std::env::temp_dir().join(format!("jouleon-cli-eval-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let out = dir.join("report.json");
        let args = parse(&[
            "--eval",
            "--runs",
            "3",
            "--seed",
            "4294967295",
            "--out",
            out.to_str().unwrap(),
        ]);
        assert_eq!(run_eval(&mut a, &zth, None, &args), 0);
        // Seeds base + 0, 1, 2 (wrapping) reached the backend, one per run.
        let seeds: Vec<Option<u32>> = log.lock().unwrap().iter().map(|r| r.options.seed).collect();
        assert_eq!(
            seeds,
            [
                Some(u32::MAX),
                Some(u32::MAX),
                Some(0),
                Some(0),
                Some(1),
                Some(1)
            ]
        );
        let report: serde_json::Value =
            serde_json::from_str(&std::fs::read_to_string(&out).unwrap()).unwrap();
        assert_eq!(report["seeds"], json!([u32::MAX, 0, 1]));
        assert_eq!(report["runs"].as_array().unwrap().len(), 3);
        let p = &report["summary"]["per_prompt"][0];
        assert_eq!(
            (p["passed"].clone(), p["runs"].clone()),
            (json!(2), json!(3))
        );
        assert_eq!(p["passed_majority"], true);
        assert_eq!(report["runs"][1]["results"][0]["tool_choice"], false);
        // A second failing run of three fails the prompt: exit code 1.
        let script = vec![
            ScriptedTurn::call("list_components", json!({})),
            ScriptedTurn::dynamic(quoting_answer),
            ScriptedTurn::call("list_components", json!({})),
            ScriptedTurn::dynamic(quoting_answer),
            call(),
            ScriptedTurn::dynamic(quoting_answer),
        ];
        let mut a = Assistant::new(
            Box::new(ScriptedBackend::new(script)),
            AssistantConfig::default(),
        );
        assert_eq!(run_eval(&mut a, &zth, None, &args), 1);
        std::fs::remove_dir_all(&dir).unwrap();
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
