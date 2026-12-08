//! The grammar of the compact tool set (#287): `field2d_extract_rl` must name its frequencies
//! (no silent DC default when the question names one), and the example calls of the prompt
//! files fit the pruned schemas of the compact set.

// The GBNF recognizer of the crate's unit tests (test-only, not part of the public API).
#[path = "../src/gbnf_match.rs"]
#[allow(dead_code)]
mod gbnf_match;

use gbnf_match::Gbnf;
use jouleon_ai::assistant::context::specs_with_project;
use jouleon_ai::assistant::ToolSet;
use jouleon_ai::tools::ToolSpec;
use jouleon_llm::protocol::grammar_for;

fn compact(name: &str) -> ToolSpec {
    ToolSet::Compact
        .specs()
        .into_iter()
        .find(|s| s.name == name)
        .unwrap()
}

fn full(name: &str) -> ToolSpec {
    ToolSet::Full
        .specs()
        .into_iter()
        .find(|s| s.name == name)
        .unwrap()
}

/// A tool call as the grammar orders it: `tool` first; `args` written by hand in the
/// grammar's member order (required members first, then optional ones in schema order; for
/// an object with variants the discriminator first, then schema order).
fn call_json(tool: &str, args: &str) -> String {
    format!(r#"{{"tool":"{tool}","arguments":{args}}}"#)
}

fn accepts(spec: &ToolSpec, args: &str) -> bool {
    Gbnf::parse(&grammar_for(std::slice::from_ref(spec), true)).accepts(&call_json(spec.name, args))
}

/// The `busbar-rl` example call of `tests/assistant/prompts.json` (members in grammar order).
const BUSBAR: &str = r#"{"template":"busbar","frequencies":[0,100000],"geometry":{"width":0.01,"thickness":0.002,"r_return":0.05},"materials":{"sigma":58000000.0}}"#;
const BUSBAR_WITHOUT_FREQUENCIES: &str = r#"{"template":"busbar","geometry":{"width":0.01,"thickness":0.002,"r_return":0.05},"materials":{"sigma":58000000.0}}"#;

#[test]
fn compact_field2d_extract_rl_requires_frequencies() {
    let spec = compact("field2d_extract_rl");
    assert!(accepts(&spec, BUSBAR));
    assert!(!accepts(&spec, BUSBAR_WITHOUT_FREQUENCIES));
    assert!(accepts(
        &spec,
        r#"{"template":"two_wire","frequencies":[0],"geometry":{"radius":0.001,"distance":0.01},"materials":{"sigma":5.8e7}}"#
    ));
    assert!(!accepts(
        &spec,
        r#"{"template":"two_wire","geometry":{"radius":0.001,"distance":0.01},"materials":{"sigma":5.8e7}}"#
    ));
    // The full schema (MCP contract) keeps frequencies optional.
    let full = full("field2d_extract_rl");
    assert!(accepts(&full, BUSBAR));
    assert!(accepts(&full, BUSBAR_WITHOUT_FREQUENCIES));
}

#[test]
fn compact_grammar_admits_the_v2_example_calls() {
    // inductor-design (standalone, no project).
    let design = compact("magnetics_design");
    let conductor = r#""conductor":{"type":"round","d":0.001,"d_outer":0.0011}"#;
    let excitation = r#""excitation":{"type":"buck","f_sw":200000.0,"i_out":20.0,"i_ripple":4.0,"v_in":48.0,"v_out":12.0}"#;
    let tail = r#""material":"example-ferrite","t_ambient":40.0,"target":{"l_target":2.2e-05}"#;
    let args = |c: &str| {
        format!(r#"{{"action":"propose",{c},"core":"example-ee-core",{excitation},{tail}}}"#)
    };
    assert!(accepts(&design, &args(conductor)));
    // action is required in the compact set (v2.12.0 review finding 4), optional in the full
    // schema (MCP contract, default evaluate).
    let without_action = format!(r#"{{{conductor},"core":"example-ee-core",{excitation},{tail}}}"#);
    assert!(!accepts(&design, &without_action));
    assert!(accepts(&full("magnetics_design"), &without_action));
    // Variants the compact set leaves out: litz wire.
    assert!(!accepts(
        &design,
        &args(r#""conductor":{"type":"litz","d_outer":0.0011}"#)
    ));
    // optimise-f-sw and igbt-drive-cycle with the open project (project optional).
    let with_project = specs_with_project(ToolSet::Compact.specs());
    let spec = |name: &str| {
        with_project
            .iter()
            .find(|s| s.name == name)
            .unwrap()
            .clone()
    };
    assert!(accepts(
        &spec("optimize_design"),
        r#"{"optimizer":{"parameters":[{"parameter":"switching_frequency","lower":16000.0,"upper":200000.0}],"objective":"total_loss"}}"#
    ));
    assert!(accepts(
        &spec("load_profile_simulate"),
        r#"{"max_points":50}"#
    ));
    // Without an open project the compact optimizer still needs one.
    assert!(!accepts(
        &compact("optimize_design"),
        r#"{"optimizer":{"parameters":[{"parameter":"switching_frequency","lower":16000.0,"upper":200000.0}],"objective":"total_loss"}}"#
    ));
}
