//! Guard against speed regressions by counting solver work instead of measuring time.
//!
//! Steps, matrix factorisations, linear solves and period integrations of a run do not depend on
//! the machine or its load, so a change that makes the solver work more fails here on every
//! computer. Run times are compared in `benchmarks/xsim` (`run.py --baseline`,
//! `work_precision.py`).
//!
//! The limits are the counts of 2026-12-28 (version 3.15.2), for steady states those of 2026-12-29
//! (jouleon-core 3.14.0, which counts the work of the whole search; before, of its last two periods), lowered on 2026-12-30 where jouleon-core
//! 5.0.1 factorises less (factors of steps cut at an event no longer displace those of recurring steps),
//! and not a physical expectation. After a change that needs
//! less work, lower them; raise one only with a reason in the commit message (for example a more
//! accurate method).

use std::path::Path;

use serde_json::Value;

/// Allowed excess over the recorded count: rounding differs between platforms and may move a step.
const MARGIN: f64 = 1.05;

fn root() -> std::path::PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn read(path: &str) -> Value {
    serde_json::from_str(&std::fs::read_to_string(root().join(path)).unwrap()).unwrap()
}

/// Counts of one run: name and value.
fn check(run: &str, counts: &[(&str, u64, u64)]) {
    for &(what, got, limit) in counts {
        // The fixed 2 lets the small counts move by a start step.
        let allowed = (limit as f64 * MARGIN) as u64 + 2;
        println!("{run}: {what} {got} (recorded {limit})");
        assert!(
            got <= allowed,
            "{run}: {got} {what}, recorded {limit}: the solver works more than before"
        );
        assert!(got > 0, "{run}: no {what} counted");
    }
}

fn count(v: &Value, path: &str) -> u64 {
    v.pointer(path)
        .and_then(Value::as_u64)
        .unwrap_or_else(|| panic!("{path} missing"))
}

/// The input of `benchmarks/xsim/xsim/tools/jouleon.py` for a benchmark case, at the relative
/// tolerance `rel_tol`.
fn benchmark_input(id: &str, rel_tol: f64) -> Value {
    let c = read(&format!("benchmarks/xsim/cases/{id}.json"));
    serde_json::json!({
        "circuit": c["circuit"],
        "initial_state": c["initial_state"],
        "t_stop": c["t_stop"],
        "dt_max": c["dt_max"],
        "rel_tol": rel_tol,
        "abs_tol": 1e-9,
        "probes": c["probes"],
        "max_points": 10,
    })
}

#[test]
fn transient_runs_need_no_more_steps_and_factorisations() {
    for (id, rel_tol, steps, factorizations, solves) in [
        ("sync-buck", 1e-4, 20404, 26, 22808),
        ("sync-buck", 1e-6, 20422, 29, 22824),
        ("diode-buck", 1e-4, 20404, 27, 23208),
        ("diode-buck", 1e-6, 20422, 30, 23224),
        ("igbt-half-bridge", 1e-4, 4066, 140, 5439),
        ("igbt-half-bridge", 1e-6, 4071, 158, 5432),
        ("rc-step", 1e-4, 500, 4, 503),
        ("rc-step", 1e-6, 502, 7, 555),
        ("rlc-ringdown", 1e-4, 3000, 4, 3003),
        ("rlc-ringdown", 1e-6, 3002, 7, 3055),
        ("cauer-thermal", 1e-4, 10006, 10, 10084),
        ("cauer-thermal", 1e-6, 10022, 12, 10230),
    ] {
        let r =
            jouleon_ai::tools::call("transient_simulate", &benchmark_input(id, rel_tol)).unwrap();
        check(
            &format!("{id} at rel_tol {rel_tol:e}"),
            &[
                (
                    "steps",
                    count(&r, "/steps_accepted") + count(&r, "/steps_rejected"),
                    steps,
                ),
                (
                    "factorisations",
                    count(&r, "/solver_stats/factorizations"),
                    factorizations,
                ),
                (
                    "linear solves",
                    count(&r, "/solver_stats/linear_solves"),
                    solves,
                ),
            ],
        );
    }
}

#[test]
fn steady_states_need_no_more_period_integrations() {
    for (case, periods, factorizations, solves) in [
        ("transient/buck-ideal-ss", 3, 9, 3044),
        ("transient/half-bridge-ss", 3, 8, 3040),
        ("transient/buck-mode1-vs-mode3", 3, 9, 3044),
        ("topology/cllc-time-domain", 6, 148, 7321),
        // These two take one period more since jouleon-core 3.15.0, which joins the currents of inductors that meet at
        // blocking rectifiers: the search takes another path to the same losses (within 1e-8).
        ("topology/bidirectional-cll-time-domain", 6, 465, 7508),
        ("topology/bidirectional-cll-time-domain-po", 11, 600, 16523),
    ] {
        let input = read(&format!("tests/reference/{case}/case.json"))["input"].clone();
        let r = jouleon_ai::tools::call("periodic_steady_state", &input).unwrap();
        check(
            case,
            &[
                (
                    "period integrations",
                    count(&r, "/iterations/period_integrations"),
                    periods,
                ),
                (
                    "factorisations",
                    count(&r, "/solver_stats/factorizations"),
                    factorizations,
                ),
                (
                    "linear solves",
                    count(&r, "/solver_stats/linear_solves"),
                    solves,
                ),
            ],
        );
    }
}
