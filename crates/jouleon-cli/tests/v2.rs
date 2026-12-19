//! End-to-end tests of `jouleon mission`, `optimize`, `magnetics` (project form) and
//! `schematic`: `--json` prints the shared tool's result unchanged, and the human-readable
//! summary is compared with a golden file in `tests/golden/` (output format only; the numbers
//! come from the tools, whose physics is verified in jouleon-core / jouleon-io).
//!
//! Regenerate the golden files after an intended change of the output format or of the
//! underlying results with `JOULEON_UPDATE_GOLDEN=1 cargo test -p jouleon-cli --test v2`, and
//! review the diff.

use std::path::{Path, PathBuf};
use std::process::{Command, Output};

use serde_json::{json, Value};

fn root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn example(name: &str) -> String {
    root()
        .join("examples/projects")
        .join(name)
        .to_string_lossy()
        .into_owned()
}

fn schematic_file() -> String {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("tests/shared/jouleon-io/data/schematic_buck.jsch.json")
        .to_string_lossy()
        .into_owned()
}

fn read(path: &str) -> Value {
    serde_json::from_str(&std::fs::read_to_string(path).unwrap()).unwrap()
}

fn run(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_jouleon"))
        .args(args)
        .output()
        .unwrap()
}

/// Stdout of a successful run.
fn stdout(args: &[&str]) -> String {
    let out = run(args);
    assert_eq!(out.status.code(), Some(0), "{args:?}: {out:?}");
    String::from_utf8(out.stdout).unwrap()
}

fn golden(name: &str, got: &str) {
    let path = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("tests/golden")
        .join(name);
    if std::env::var("JOULEON_UPDATE_GOLDEN").as_deref() == Ok("1") {
        std::fs::write(&path, got).unwrap();
        return;
    }
    let want = std::fs::read_to_string(&path)
        .unwrap_or_else(|e| panic!("{}: {e} (set JOULEON_UPDATE_GOLDEN=1)", path.display()));
    assert_eq!(got, want, "{name} differs from the golden file");
}

#[test]
fn mission_summary_and_json() {
    let p = example("buck-drive-cycle.jouleon");
    golden("mission.txt", &stdout(&["mission", &p]));
    let got: Value =
        serde_json::from_str(&stdout(&["mission", "--json", "--max-points", "50", &p])).unwrap();
    let want = jouleon_ai::tools::call(
        "load_profile_simulate",
        &json!({ "project": read(&p), "max_points": 50 }),
    )
    .unwrap();
    assert_eq!(got, want);
}

#[test]
fn mission_reads_a_csv_profile() {
    let dir = std::env::temp_dir().join(format!("jouleon-cli-v2-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let csv = dir.join("profile.csv");
    std::fs::write(&csv, "time [s];load_current [A]\n0;10\n20;25\n40;10\n").unwrap();
    let p = example("buck-drive-cycle.jouleon");
    let out = stdout(&["mission", "--csv", csv.to_str().unwrap(), &p]);
    assert!(out.contains("channels load_current\n"), "{out}");
    std::fs::remove_dir_all(&dir).unwrap();
}

#[test]
fn mission_lifetime_and_hysteresis_options() {
    let p = example("buck-drive-cycle.jouleon");
    golden(
        "mission-lifetime.txt",
        &stdout(&["mission", "--lifetime", "lesit", "--hysteresis", "0.5", &p]),
    );
    let got: Value = serde_json::from_str(&stdout(&[
        "mission",
        "--json",
        "--max-points",
        "0",
        "--lifetime",
        "bayerer",
        "--t-on",
        "2",
        "--i-bond",
        "10",
        "--v-block",
        "1200",
        "--d-bond",
        "300e-6",
        &p,
    ]))
    .unwrap();
    let want = jouleon_ai::tools::call(
        "load_profile_simulate",
        &json!({ "project": read(&p), "max_points": 0, "lifetime": { "model": "bayerer",
            "t_on": 2.0, "i_bond": 10.0, "v_block": 1200.0, "d_bond": 300e-6 } }),
    )
    .unwrap();
    assert_eq!(got, want);
    assert!(got["devices"][0]["lifetime"]["damage"].as_f64().unwrap() > 0.0);
    let out = run(&["mission", "--lifetime", "bayerer", &p]);
    assert_eq!(out.status.code(), Some(2));
    let out = run(&["mission", "--lifetime", "nope", &p]);
    assert_eq!(out.status.code(), Some(2));
}

#[test]
fn magnetics_transformer_section_and_project() {
    let dir = std::env::temp_dir().join(format!("jouleon-cli-tr-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let t = jouleon_ai::tools::call("transformer_design", &json!({ "example": true })).unwrap()
        ["design"]
        .clone();
    let file = dir.join("transformer.json");
    std::fs::write(&file, t.to_string()).unwrap();
    let f = file.to_str().unwrap();
    golden("transformer.txt", &stdout(&["magnetics", f]));
    let got: Value = serde_json::from_str(&stdout(&["magnetics", "--json", f])).unwrap();
    let want = jouleon_ai::tools::call("transformer_design", &json!({ "transformer": t })).unwrap();
    assert_eq!(got, want);
    // A project with a transformer section and --transformer.
    let mut p = read(&example("buck-inductor.jouleon"));
    p["format_version"] = json!(12);
    p["transformer"] = t;
    let pf = dir.join("project.jouleon");
    std::fs::write(&pf, p.to_string()).unwrap();
    let out = stdout(&["magnetics", "--transformer", pf.to_str().unwrap()]);
    assert!(out.starts_with("Transformer: L_m = "), "{out}");
    std::fs::remove_dir_all(&dir).unwrap();
}

#[test]
fn optimize_summary_and_json() {
    let p = example("buck-optimizer.jouleon");
    golden("optimize.txt", &stdout(&["optimize", &p]));
    golden(
        "optimize-sweep.txt",
        &stdout(&["optimize", "--sweep", "--points", "5", &p]),
    );
    let got: Value = serde_json::from_str(&stdout(&["optimize", "--json", &p])).unwrap();
    let want = jouleon_ai::tools::call("optimize_design", &json!({ "project": read(&p) })).unwrap();
    assert_eq!(got, want);
    // The project file is a proposal source only: unchanged on disk.
    assert_eq!(read(&p), read(&example("buck-optimizer.jouleon")));
}

/// v2.13.0: `jouleon optimize --surrogate`. `--json` prints the shared tool's result; the
/// summary is checked against that result row by row instead of a golden file, because which
/// points the surrogate picks depends on the last bits of the platform's math library.
#[test]
fn optimize_surrogate_summary_and_json() {
    let p = example("buck-optimizer.jouleon");
    let flags = [
        "optimize",
        "--surrogate",
        "--surrogate-model",
        "rbf",
        "--max-rounds",
        "3",
    ];
    let mut with_json: Vec<&str> = flags.to_vec();
    with_json.extend(["--json", &p]);
    let got: Value = serde_json::from_str(&stdout(&with_json)).unwrap();
    let want = jouleon_ai::tools::call(
        "optimize_design",
        &json!({ "project": read(&p), "surrogate": true, "surrogate_model": "rbf",
                 "max_rounds": 3 }),
    )
    .unwrap();
    assert_eq!(got, want);
    let mut summary: Vec<&str> = flags.to_vec();
    summary.push(&p);
    let out = stdout(&summary);
    let g = &want["surrogate"];
    let lines: Vec<&str> = out.lines().collect();
    assert_eq!(lines[0], "Proposal (the project file is not changed):");
    assert!(
        out.contains(&format!(
            "Surrogate rbf: {} kernel runs ({} failed), {} start points, {} of at most 3 rounds",
            g["kernel_runs"], g["failed_runs"], g["initial_samples"], g["rounds"]
        )),
        "{out}"
    );
    assert!(out.contains("estimate: the surrogate's prediction before the run, not a result"));
    assert!(out.contains(
        "round  role       switching_frequency [Hz]  kernel total_loss [W]  estimate ± std [W]"
    ));
    // One row per checked point: round, role, x, kernel objective, estimate ± std.
    let checked = g["checked"].as_array().unwrap();
    assert!(!checked.is_empty());
    let rows: Vec<&&str> = lines
        .iter()
        .filter(|l| l.starts_with("      ") && !l.contains("round"))
        .collect();
    assert_eq!(rows.len(), checked.len(), "{out}");
    for (row, c) in rows.iter().zip(checked) {
        let cells: Vec<&str> = row.split_whitespace().collect();
        assert_eq!(cells[0], c["round"].to_string(), "{row}");
        assert_eq!(cells[1], c["role"].as_str().unwrap(), "{row}");
        assert_eq!(
            cells[2],
            format!("{:.6e}", c["x"][0].as_f64().unwrap()),
            "{row}"
        );
        assert_eq!(
            cells[3],
            format!("{:.6}", c["objective"].as_f64().unwrap()),
            "{row}"
        );
        let e = &c["estimate"];
        assert_eq!(
            cells[4],
            format!("{:.6}", e["objective"].as_f64().unwrap()),
            "{row}"
        );
        assert_eq!(cells[5], "±", "{row}");
        assert_eq!(
            cells[6],
            format!("{:.3e}", e["objective_std"].as_f64().unwrap()),
            "{row}"
        );
    }
    // The best point is marked once and is the proposal.
    let best: Vec<&&&str> = rows.iter().filter(|r| r.ends_with("<- best")).collect();
    let proposal = &want["proposal"];
    if g["best_round"] != json!(0) {
        assert_eq!(best.len(), 1, "{out}");
        let x = format!(
            "{:.6e}",
            proposal["parameters"][0]["value"].as_f64().unwrap()
        );
        assert!(best[0].contains(&x), "{out}");
    }
    assert!(out.contains(&format!(
        "total_loss = {:.6} W",
        proposal["objective_value"].as_f64().unwrap()
    )));
    // The project file is unchanged on disk.
    assert_eq!(read(&p), read(&example("buck-optimizer.jouleon")));
    // The MLP is selectable.
    let mlp: Value = serde_json::from_str(&stdout(&[
        "optimize",
        "--surrogate",
        "--surrogate-model",
        "mlp",
        "--max-rounds",
        "1",
        "--json",
        &p,
    ]))
    .unwrap();
    assert_eq!(mlp["surrogate"]["model"], json!("mlp"));
    assert_eq!(mlp["surrogate"]["max_rounds"], json!(1));
    // Usage errors (exit code 2): surrogate with --sweep, surrogate options without
    // --surrogate, a round count out of range (the tool's error).
    for args in [
        vec!["optimize", "--surrogate", "--sweep", &p],
        vec!["optimize", "--surrogate-model", "mlp", &p],
        vec!["optimize", "--max-rounds", "2", &p],
        vec!["optimize", "--surrogate", "--max-rounds", "0", &p],
        vec![
            "optimize",
            "--surrogate",
            "--surrogate-model",
            "kriging",
            &p,
        ],
    ] {
        let out = run(&args);
        assert_eq!(out.status.code(), Some(2), "{args:?}: {out:?}");
    }
}

#[test]
fn optimize_sweep_with_outputs() {
    let p = example("buck-optimizer.jouleon");
    let args = [
        "optimize",
        "--sweep",
        "--points",
        "3",
        "--outputs",
        "total_loss,p_out",
    ];
    let mut with_json: Vec<&str> = args.to_vec();
    with_json.extend(["--json", &p]);
    let got: Value = serde_json::from_str(&stdout(&with_json)).unwrap();
    let want = jouleon_ai::tools::call(
        "optimize_design",
        &json!({ "project": read(&p), "mode": "sweep", "points": 3, "spacing": "linear",
                 "outputs": ["total_loss", "p_out"] }),
    )
    .unwrap();
    assert_eq!(got, want);
    let mut summary: Vec<&str> = args.to_vec();
    summary.push(&p);
    let out = stdout(&summary);
    assert!(out.contains("p_out = 360.000000 W"), "{out}");
}

#[test]
fn magnetics_design_summary_and_json() {
    let p = example("buck-inductor-design.jouleon");
    golden("magnetics-design.txt", &stdout(&["magnetics", &p]));
    let out = stdout(&["magnetics", "--l-target", "22e-6", &p]);
    golden("magnetics-propose.txt", &out);
    let got: Value = serde_json::from_str(&stdout(&["magnetics", "--json", &p])).unwrap();
    let want =
        jouleon_ai::tools::call("magnetics_design", &json!({ "project": read(&p) })).unwrap();
    assert_eq!(got, want);
    // --l-target needs a project.
    let out = run(&["magnetics", "--l-target", "1e-5", &schematic_file()]);
    assert_eq!(out.status.code(), Some(2));
}

#[test]
fn schematic_netlist_placement_and_simulation() {
    let f = schematic_file();
    let spice = stdout(&["schematic", &f]);
    golden("schematic.cir", &spice);
    // SPICE back to a placed schematic.
    let dir = std::env::temp_dir().join(format!("jouleon-cli-sch-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let cir = dir.join("buck.cir");
    std::fs::write(&cir, &spice).unwrap();
    let placed: Value = serde_json::from_str(&stdout(&[
        "schematic",
        "--from-spice",
        cir.to_str().unwrap(),
    ]))
    .unwrap();
    assert_eq!(placed["format_version"], json!(1));
    // Simulation with an options file.
    let opts = dir.join("opts.json");
    std::fs::write(
        &opts,
        r#"{ "t_stop": 2e-5, "dt_max": 1e-7, "sample_times": [2e-5] }"#,
    )
    .unwrap();
    let got: Value = serde_json::from_str(&stdout(&[
        "schematic",
        "--simulate",
        opts.to_str().unwrap(),
        &f,
    ]))
    .unwrap();
    let want = jouleon_ai::tools::call(
        "schematic_simulate",
        &json!({ "schematic": read(&f), "t_stop": 2e-5, "dt_max": 1e-7, "sample_times": [2e-5] }),
    )
    .unwrap();
    assert_eq!(got, want);
    let mut timed: Value = serde_json::from_str(&stdout(&[
        "schematic",
        "--simulate",
        opts.to_str().unwrap(),
        "--timing",
        &f,
    ]))
    .unwrap();
    let t = timed.as_object_mut().unwrap().remove("compute_time_s");
    assert!(t.and_then(|t| t.as_f64()).is_some_and(|t| t > 0.0));
    assert_eq!(timed, want);
    std::fs::remove_dir_all(&dir).unwrap();
}

#[test]
fn v2_commands_exit_2_on_bad_input() {
    for args in [
        vec!["mission", "/no/such/file.jouleon"],
        vec!["optimize", "/no/such/file.jouleon"],
        vec!["schematic", "/no/such/file.jsch.json"],
    ] {
        assert_eq!(run(&args).status.code(), Some(2), "{args:?}");
    }
    // A project without load profile / optimizer: the tool error, exit 2.
    let out = run(&["mission", &example("buck-optimizer.jouleon")]);
    assert_eq!(out.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&out.stderr).contains("load_profile"));
    let out = run(&["optimize", &example("buck-drive-cycle.jouleon")]);
    assert_eq!(out.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&out.stderr).contains("optimizer"));
}
