//! Subcommands of the 2.0 tools: `mission`, `optimize`, `schematic` and the project form of
//! `magnetics`. Each runs one shared tool of `jouleon_ai::tools` and prints its result as a
//! summary (values printed, never computed) or, with `--json`, unchanged.

use std::fmt::Write;
use std::path::Path;

use serde_json::{json, Value};

/// Reads a text file (`-` = stdin); prints the error and returns `None` on failure.
pub fn read_text(input: &Path) -> Option<String> {
    let text = if input == Path::new("-") {
        let mut s = String::new();
        std::io::Read::read_to_string(&mut std::io::stdin(), &mut s).map(|_| s)
    } else {
        std::fs::read_to_string(input)
    };
    match text {
        Ok(t) => Some(t),
        Err(e) => {
            eprintln!("error: cannot read {}: {e}", input.display());
            None
        }
    }
}

/// Reads a JSON file (`-` = stdin).
fn read_json(input: &Path) -> Option<Value> {
    let text = read_text(input)?;
    match serde_json::from_str(&text) {
        Ok(v) => Some(v),
        Err(e) => {
            eprintln!("error: {} is not valid JSON: {e}", input.display());
            None
        }
    }
}

/// Runs `tool` and prints the summary or the JSON; returns the exit code (0 ok, 2 error).
fn run(tool: &str, args: &Value, json_out: bool, summary: fn(&Value) -> String) -> u8 {
    match jouleon_ai::tools::call(tool, args) {
        Ok(r) if json_out => {
            println!("{r:#}");
            0
        }
        Ok(r) => {
            print!("{}", summary(&r));
            0
        }
        Err(e) => {
            eprintln!("error: {tool}: {e}");
            2
        }
    }
}

fn num(v: &Value) -> f64 {
    v.as_f64().unwrap_or(f64::NAN)
}

/// `jouleon mission`: `load_profile_simulate` of a project (`--csv` replaces its profile).
pub fn mission(
    input: &Path,
    csv: Option<&Path>,
    max_points: usize,
    json_out: bool,
    hysteresis: Option<f64>,
    lifetime: Option<Value>,
) -> u8 {
    let Some(project) = read_json(input) else {
        return 2;
    };
    let mut args = json!({ "project": project, "max_points": max_points });
    if let Some(h) = hysteresis {
        args["rainflow_hysteresis"] = json!(h);
    }
    if let Some(l) = lifetime {
        args["lifetime"] = l;
    }
    if let Some(path) = csv {
        let Some(text) = read_text(path) else {
            return 2;
        };
        args["load_profile_csv"] = json!(text);
    }
    run("load_profile_simulate", &args, json_out, mission_summary)
}

/// Summary of a `load_profile_simulate` result.
pub fn mission_summary(r: &Value) -> String {
    let mut s = String::new();
    let _ = writeln!(
        s,
        "Mission: {} steps over {:.3} s, channels {}",
        r["steps"],
        num(&r["duration_s"]),
        r["channels"]
            .as_array()
            .map(|c| c
                .iter()
                .filter_map(Value::as_str)
                .collect::<Vec<_>>()
                .join(", "))
            .unwrap_or_default()
    );
    for d in r["devices"].as_array().into_iter().flatten() {
        let _ = writeln!(
            s,
            "  {:<14} T_j,max = {:8.3} °C  T_j,min = {:8.3} °C  ΔT_j,max = {:7.3} K  cycles = {:6.1}  E = {:.6e} J",
            d["part"].as_str().unwrap_or_default(),
            num(&d["t_j_max_c"]),
            num(&d["t_j_min_c"]),
            num(&d["delta_t_j_max_k"]),
            num(&d["cycles_total"]),
            num(&d["energy_j"])
        );
        if let Some(l) = d.get("lifetime") {
            let _ = writeln!(
                s,
                "  {:<14} damage = {:.6e} per mission, life = {} ({} cycles outside the model range)",
                "",
                num(&l["damage"]),
                l["life_s"]
                    .as_f64()
                    .map_or("no damage".to_string(), |t| format!("{t:.6e} s")),
                l["cycles_outside_range"]
            );
        }
    }
    s
}

/// `jouleon magnetics --transformer` (a project) or a transformer section file:
/// `transformer_design`.
pub fn transformer(args: Value, json_out: bool) -> u8 {
    run("transformer_design", &args, json_out, transformer_summary)
}

/// Summary of a `transformer_design` result.
pub fn transformer_summary(r: &Value) -> String {
    let mut s = String::new();
    let _ = writeln!(
        s,
        "Transformer: L_m = {:.6e} H, L_leak = {:.6e} H, B_peak = {:.4} T (margin {:.3})",
        num(&r["l_m"]),
        num(&r["l_leak"]),
        num(&r["b_peak"]),
        num(&r["saturation_margin"])
    );
    for (k, w) in r["windings"].as_array().into_iter().flatten().enumerate() {
        let _ = writeln!(
            s,
            "  winding {k}: I_rms = {:8.3} A  R_dc = {:.6e} Ω  F_R = {:6.3}  P = {:8.4} W",
            num(&w["i_rms"]),
            num(&w["r_dc"]),
            num(&w["f_r_fundamental"]),
            num(&w["p"])
        );
    }
    let _ = writeln!(
        s,
        "  P_core = {:.4} W  P_winding = {:.4} W  P_total = {:.4} W  T = {:.2} °C (ΔT = {:.2} K)",
        num(&r["p_core"]),
        num(&r["p_winding"]),
        num(&r["p_total"]),
        num(&r["t"]),
        num(&r["delta_t"])
    );
    for w in r["warnings"].as_array().into_iter().flatten() {
        let _ = writeln!(s, "  warning: {w}");
    }
    s
}

/// Surrogate inputs of `jouleon optimize --surrogate` (`optimize_design` with
/// `surrogate: true`); `None` fields keep the tool's defaults.
pub struct Surrogate {
    /// `surrogate_model`: `"rbf"` or `"mlp"`.
    pub model: Option<&'static str>,
    /// `max_rounds` (count).
    pub max_rounds: Option<usize>,
}

/// `jouleon optimize`: `optimize_design` of a project with its optimizer section.
pub fn optimize(
    input: &Path,
    sweep: bool,
    points: usize,
    log: bool,
    outputs: &[String],
    surrogate: Option<Surrogate>,
    json_out: bool,
) -> u8 {
    let Some(project) = read_json(input) else {
        return 2;
    };
    let mut args = json!({ "project": project });
    if let Some(s) = surrogate {
        args["surrogate"] = json!(true);
        if let Some(m) = s.model {
            args["surrogate_model"] = json!(m);
        }
        if let Some(n) = s.max_rounds {
            args["max_rounds"] = json!(n);
        }
    }
    if sweep {
        args["mode"] = json!("sweep");
        args["points"] = json!(points);
        args["spacing"] = json!(if log { "log" } else { "linear" });
        if !outputs.is_empty() {
            args["outputs"] = json!(outputs);
        }
    }
    run("optimize_design", &args, json_out, optimize_summary)
}

/// Summary of an `optimize_design` result (optimize or sweep).
pub fn optimize_summary(r: &Value) -> String {
    let mut s = String::new();
    let unit = r["proposal"]["objective_unit"]
        .as_str()
        .or(r["objective_unit"].as_str())
        .unwrap_or_default()
        .to_string();
    if r["mode"] == "sweep" {
        let axes = r["axes"].as_array().cloned().unwrap_or_default();
        let names: Vec<String> = axes
            .iter()
            .map(|a| {
                format!(
                    "{} [{}]",
                    a["parameter"].as_str().unwrap_or_default(),
                    a["unit"].as_str().unwrap_or_default()
                )
            })
            .collect();
        let _ = writeln!(
            s,
            "Sweep of {} ({} points, {} failed); objective {} [{unit}]",
            names.join(", "),
            r["points"].as_array().map_or(0, Vec::len),
            r["failed"],
            r["objective"].as_str().unwrap_or_default()
        );
        for (k, p) in r["points"].as_array().into_iter().flatten().enumerate() {
            let x: Vec<String> = p["x"]
                .as_array()
                .into_iter()
                .flatten()
                .map(|v| format!("{:.6e}", num(v)))
                .collect();
            let best = if r["best_index"].as_u64() == Some(k as u64) {
                "  <- best"
            } else {
                ""
            };
            match p["error"].as_str() {
                Some(e) => {
                    let _ = writeln!(s, "  {:<40} failed: {e}", x.join(", "));
                }
                None => {
                    let _ = writeln!(
                        s,
                        "  {:<40} {:.6}{}{best}",
                        x.join(", "),
                        num(&p["objective"]),
                        if p["feasible"] == true {
                            ""
                        } else {
                            " (infeasible)"
                        }
                    );
                    if let Some(values) = p["values"].as_object() {
                        let units = r["outputs"].as_array().cloned().unwrap_or_default();
                        let parts: Vec<String> = values
                            .iter()
                            .map(|(k, v)| {
                                let unit = units
                                    .iter()
                                    .find(|o| o["key"] == k.as_str())
                                    .and_then(|o| o["unit"].as_str())
                                    .unwrap_or_default();
                                match v.as_f64() {
                                    Some(x) => format!("{k} = {x:.6} {unit}"),
                                    None => format!("{k} = -"),
                                }
                            })
                            .collect();
                        let _ = writeln!(s, "      {}", parts.join(", "));
                    }
                }
            }
        }
    } else {
        let p = &r["proposal"];
        let _ = writeln!(s, "Proposal (the project file is not changed):");
        for q in p["parameters"].as_array().into_iter().flatten() {
            let _ = writeln!(
                s,
                "  {} = {:.6e} {}",
                q["parameter"].as_str().unwrap_or_default(),
                num(&q["value"]),
                q["unit"].as_str().unwrap_or_default()
            );
        }
        let _ = writeln!(
            s,
            "  {} = {:.6} {unit}  feasible = {}  converged = {}  evaluations = {} ({} failed)",
            p["objective"].as_str().unwrap_or_default(),
            num(&p["objective_value"]),
            p["feasible"],
            p["converged"],
            p["evaluations"],
            p["failed_evaluations"]
        );
        if r["surrogate"].is_object() {
            surrogate_summary(&mut s, r, &unit);
        }
        let pr = &r["predicted"];
        let _ = writeln!(s, "Predicted: total loss {:.6} W", num(&pr["total_loss_w"]));
        for d in pr["devices"].as_array().into_iter().flatten() {
            let _ = writeln!(
                s,
                "  {:<14} T_j = {:.3} °C",
                d["part"].as_str().unwrap_or_default(),
                num(&d["t_j_c"])
            );
        }
    }
    s
}

/// The surrogate part of an `optimize_design` result: the run and a table of the
/// kernel-checked points (round, role, x, kernel objective, the surrogate's estimate ± std).
/// Values are printed as the tool returns them; the best point is the row whose parameters and
/// objective are the proposal's.
fn surrogate_summary(s: &mut String, r: &Value, unit: &str) {
    let g = &r["surrogate"];
    let p = &r["proposal"];
    let _ = writeln!(
        s,
        "Surrogate {}: {} kernel runs ({} failed), {} start points, {} of at most {} rounds, \
         converged = {}; best point from round {} ({})",
        g["model"].as_str().unwrap_or_default(),
        g["kernel_runs"],
        g["failed_runs"],
        g["initial_samples"],
        g["rounds"],
        g["max_rounds"],
        g["converged"],
        g["best_round"],
        g["best_role"].as_str().unwrap_or_default()
    );
    let _ = writeln!(
        s,
        "Kernel-checked points (kernel: a project run; estimate: the surrogate's prediction \
         before the run, not a result):"
    );
    let params: Vec<&Value> = p["parameters"].as_array().into_iter().flatten().collect();
    let best_x: Vec<&Value> = params.iter().map(|q| &q["value"]).collect();
    let x_head = params
        .iter()
        .map(|q| {
            format!(
                "{} [{}]",
                q["parameter"].as_str().unwrap_or_default(),
                q["unit"].as_str().unwrap_or_default()
            )
        })
        .collect::<Vec<_>>()
        .join(", ");
    let rows: Vec<(&Value, String)> = g["checked"]
        .as_array()
        .into_iter()
        .flatten()
        .map(|c| {
            let x = c["x"]
                .as_array()
                .into_iter()
                .flatten()
                .map(|v| format!("{:.6e}", num(v)))
                .collect::<Vec<_>>()
                .join(", ");
            (c, x)
        })
        .collect();
    let w = rows
        .iter()
        .map(|(_, x)| x.chars().count())
        .chain([x_head.chars().count()])
        .max()
        .unwrap_or_default();
    let objective = p["objective"].as_str().unwrap_or_default();
    let kernel_head = format!("kernel {objective} [{unit}]");
    let kw = kernel_head.chars().count().max(14);
    let _ = writeln!(
        s,
        "  {:>5}  {:<9}  {x_head:<w$}  {kernel_head:<kw$}  estimate ± std [{unit}]",
        "round", "role"
    );
    for (c, x) in &rows {
        let kernel = match c["error"].as_str() {
            Some(e) => format!("failed: {e}"),
            None if c["feasible"] == true => format!("{:.6}", num(&c["objective"])),
            None => format!("{:.6} (infeasible)", num(&c["objective"])),
        };
        let estimate = match c["estimate"].as_object() {
            Some(e) => format!(
                "{:.6} ± {:.3e}",
                num(&e["objective"]),
                num(&e["objective_std"])
            ),
            None => "-".to_string(),
        };
        let x_values: Vec<&Value> = c["x"].as_array().into_iter().flatten().collect();
        let best = if x_values == best_x && c["objective"] == p["objective_value"] {
            "  <- best"
        } else {
            ""
        };
        let _ = writeln!(
            s,
            "  {:>5}  {:<9}  {x:<w$}  {kernel:<kw$}  {estimate}{best}",
            c["round"].to_string(),
            c["role"].as_str().unwrap_or_default()
        );
    }
}

/// `jouleon schematic`: `schematic_to_netlist` (SPICE out of a schematic, or a placed
/// schematic out of a SPICE netlist with `--from-spice`), or with `--simulate OPTIONS`
/// `schematic_simulate` with the options of the JSON file (`timing`: add `compute_time_s`, s).
pub fn schematic(
    input: &Path,
    from_spice: bool,
    simulate: Option<&Path>,
    json_out: bool,
    timing: bool,
) -> u8 {
    if from_spice {
        let Some(text) = read_text(input) else {
            return 2;
        };
        return match jouleon_ai::tools::call("schematic_to_netlist", &json!({ "spice": text })) {
            Ok(r) if json_out => {
                println!("{r:#}");
                0
            }
            Ok(r) => {
                println!("{:#}", r["schematic"]);
                0
            }
            Err(e) => {
                eprintln!("error: schematic_to_netlist: {e}");
                2
            }
        };
    }
    let Some(schematic) = read_json(input) else {
        return 2;
    };
    if let Some(opts) = simulate {
        let Some(mut args) = read_json(opts) else {
            return 2;
        };
        let Some(o) = args.as_object_mut() else {
            eprintln!("error: {} must hold a JSON object", opts.display());
            return 2;
        };
        o.insert("schematic".into(), schematic);
        return match crate::call_timed("schematic_simulate", &args, timing) {
            Ok(r) => {
                println!("{r:#}");
                0
            }
            Err(e) => {
                eprintln!("error: schematic_simulate: {e}");
                2
            }
        };
    }
    run(
        "schematic_to_netlist",
        &json!({ "schematic": schematic }),
        json_out,
        schematic_summary,
    )
}

/// Summary of a `schematic_to_netlist` result: the SPICE text and the warnings.
pub fn schematic_summary(r: &Value) -> String {
    let mut s = r["spice"].as_str().unwrap_or_default().to_string();
    for w in r["warnings"].as_array().into_iter().flatten() {
        let _ = writeln!(
            s,
            "* warning: {}",
            w["message"].as_str().unwrap_or_default()
        );
    }
    s
}

/// `jouleon magnetics` with a project file: `magnetics_design` (evaluate, or propose with
/// `l_target` in H).
pub fn magnetics_design(project: Value, l_target: Option<f64>, json_out: bool) -> u8 {
    let mut args = json!({ "project": project });
    if let Some(l) = l_target {
        args["action"] = json!("propose");
        args["target"] = json!({ "l_target": l });
    }
    run(
        "magnetics_design",
        &args,
        json_out,
        magnetics_design_summary,
    )
}

/// Summary of a `magnetics_design` result.
pub fn magnetics_design_summary(r: &Value) -> String {
    let mut s = String::new();
    let line = |s: &mut String, x: &Value| {
        let _ = writeln!(
            s,
            "  L = {:.6e} H  B_peak = {:.4} T  B_sat = {:.4} T  margin = {:.4}  P_core = {:.4} W  P_winding = {:.4} W  T = {:.2} °C",
            num(&x["reluctance"]["l"]),
            num(&x["b_peak"]),
            num(&x["b_sat"]),
            num(&x["saturation_margin"]),
            num(&x["p_core"]),
            num(&x["p_winding"]),
            num(&x["t"])
        );
    };
    if r["action"] == "propose" {
        let _ = writeln!(
            s,
            "Proposal (nothing is changed): smallest N = {}, {} feasible designs, best first:",
            r["smallest_turns"], r["candidates_total"]
        );
        for c in r["candidates"].as_array().into_iter().flatten() {
            let _ = writeln!(s, "N = {}  l_g = {:.6e} m", c["turns"], num(&c["l_g"]));
            line(&mut s, &c["result"]);
        }
    } else {
        let _ = writeln!(s, "Magnetics design:");
        line(&mut s, &r["result"]);
    }
    s
}
