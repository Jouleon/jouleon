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
    root()
        .join("crates/jouleon-io/tests/data/schematic_buck.jsch.json")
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
