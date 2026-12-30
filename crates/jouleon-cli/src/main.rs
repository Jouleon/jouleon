//! `jouleon` command line.

use std::net::{IpAddr, SocketAddr};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

use clap::{Parser, Subcommand};

mod assistant;
mod v2;
mod vcs;

#[derive(Parser)]
#[command(
    name = "jouleon",
    version,
    about = "Jouleon – electro-thermal loss simulation for power electronics"
)]
struct Cli {
    #[command(subcommand)]
    command: Command,
}

/// Inline example devices of the mode-1 topology subcommands (generic values, not a datasheet;
/// the library parts are available through the tools).
#[derive(clap::Args)]
struct DeviceArgs {
    /// MOSFET on-state resistance R_DS(on) at 25 °C in Ω (all MOSFETs).
    #[arg(long, default_value_t = 0.01)]
    r_ds_on: f64,
    /// MOSFET turn-on energy at `--i-ref` and `--v-ref` in J.
    #[arg(long, default_value_t = 0.0)]
    e_on: f64,
    /// MOSFET turn-off energy at `--i-ref` and `--v-ref` in J.
    #[arg(long, default_value_t = 0.0)]
    e_off: f64,
    /// Change of the turn-on energy per K above 25 °C, relative (1/K).
    #[arg(long, default_value_t = 0.0)]
    e_on_tc: f64,
    /// Change of the turn-off energy per K above 25 °C, relative (1/K).
    #[arg(long, default_value_t = 0.0)]
    e_off_tc: f64,
    /// Freewheeling device of the test that gave `--e-on`; without it: not stated.
    #[arg(long, value_enum)]
    e_on_diode: Option<Recovery>,
    /// Second turn-on energy in J, measured with the other kind of freewheeling device; needs `--e-on-diode`.
    #[arg(long, requires = "e_on_diode")]
    e_on_other: Option<f64>,
    /// Change of the second turn-on energy per K above 25 °C, relative (1/K).
    #[arg(long, requires = "e_on_other")]
    e_on_other_tc: Option<f64>,
    /// The MOSFETs conduct in reverse without recovery (GaN HEMT).
    #[arg(long)]
    recovery_free: bool,
    /// Kind of the rectifier diode: a SiC Schottky diode is `without-recovery`. Needs a rectifier diode; not for
    /// the full bridge, whose primary switches turn on without E_on.
    #[arg(long, value_enum)]
    diode_recovery: Option<Recovery>,
    /// Rectifier diode reverse-recovery energy at `--i-ref` and `--v-ref` in J.
    #[arg(long, default_value_t = 0.0)]
    e_rec: f64,
    /// Test current of the switching energies in A.
    #[arg(long, default_value_t = 50.0)]
    i_ref: f64,
    /// Test voltage of the switching energies in V.
    #[arg(long, default_value_t = 400.0)]
    v_ref: f64,
    /// Rectifier diode threshold voltage V_F0 in V.
    #[arg(long, default_value_t = 0.5)]
    v_f0: f64,
    /// Rectifier diode slope resistance r_F in Ω.
    #[arg(long, default_value_t = 0.01)]
    r_f: f64,
    /// Junction temperature of every device in °C.
    #[arg(long, default_value_t = 25.0)]
    t_j: f64,
}

impl DeviceArgs {
    fn mosfet(&self) -> serde_json::Value {
        let mut freewheel = serde_json::json!({ "recovery_free": self.recovery_free });
        if let Some(d) = self.e_on_diode {
            freewheel["e_on_diode"] = d.key().into();
        }
        if let Some(e) = self.e_on_other {
            freewheel["e_on_other"] =
                serde_json::json!({ "e_ref": e, "tc": self.e_on_other_tc.unwrap_or(0.0) });
        }
        serde_json::json!({ "r_ds_on_25": self.r_ds_on, "e_on_ref": self.e_on,
            "e_off_ref": self.e_off, "e_on_tc": self.e_on_tc, "e_off_tc": self.e_off_tc,
            "i_ref": self.i_ref, "v_ref": self.v_ref, "freewheel": freewheel })
    }
    fn diode(&self) -> serde_json::Value {
        serde_json::json!({ "v_f0": self.v_f0, "r_f": self.r_f, "e_rec_ref": self.e_rec,
            "i_ref": self.i_ref, "v_ref": self.v_ref, "recovery": self.diode_recovery.map(Recovery::key) })
    }
    /// `<role>_device` (synchronous) or `<role>_diode` into `args`.
    fn rectifier(&self, args: &mut serde_json::Value, role: &str, sync: bool) {
        if sync {
            args[format!("{role}_device")] = self.mosfet();
        } else {
            args[format!("{role}_diode")] = self.diode();
        }
    }
}

/// Kind of a freewheeling device.
#[derive(Clone, Copy, clap::ValueEnum)]
enum Recovery {
    /// Body diode or another pn diode.
    WithRecovery,
    /// SiC Schottky diode or GaN HEMT.
    WithoutRecovery,
}

impl Recovery {
    /// Name in the tool arguments.
    fn key(self) -> &'static str {
        match self {
            Recovery::WithRecovery => "with_recovery",
            Recovery::WithoutRecovery => "without_recovery",
        }
    }
}

/// Power flow direction of the resonant converters.
#[derive(Clone, Copy, clap::ValueEnum)]
enum Direction {
    /// Primary DC side to secondary DC side.
    Forward,
    /// Secondary DC side to primary DC side.
    Reverse,
}

impl Direction {
    fn as_str(self) -> &'static str {
        match self {
            Direction::Forward => "forward",
            Direction::Reverse => "reverse",
        }
    }
}

/// Steady state behind the losses of the resonant converters.
#[derive(Clone, Copy, clap::ValueEnum)]
enum ResonantMethod {
    /// Exact steady state of the switched circuit with the on-resistances in the tank.
    Exact,
    /// First-harmonic approximation.
    Fha,
}

impl ResonantMethod {
    fn as_str(self) -> &'static str {
        match self {
            ResonantMethod::Exact => "exact",
            ResonantMethod::Fha => "fha",
        }
    }
}

/// Runs a loss tool and prints its summary (or the JSON result).
fn run_topology(
    title: &str,
    tool: &str,
    args: serde_json::Value,
    json: bool,
    dev: &DeviceArgs,
) -> Result<(), Box<dyn std::error::Error>> {
    let has_diode = args
        .as_object()
        .is_some_and(|a| a.keys().any(|k| k.ends_with("_diode")));
    if dev.diode_recovery.is_some() && tool == "full_bridge_losses" {
        return Err(
            "--diode-recovery has no effect here: the primary switches of the full bridge \
             turn on without E_on"
                .into(),
        );
    }
    if dev.diode_recovery.is_some() && !has_diode {
        return Err("--diode-recovery needs a rectifier diode; this circuit is calculated with MOSFETs only \
             (boost: add --diode; isolated converters: leave out --sync-rectifier)"
            .into());
    }
    let r = jouleon_ai::tools::call(tool, &args)?;
    if json {
        println!("{r:#}");
        return Ok(());
    }
    println!("{title}");
    for (k, label) in [
        ("mode", "mode"),
        ("duty", "duty"),
        ("direction", "direction"),
        ("method", "method"),
        ("l_lk_h", "L_lk (H)"),
        ("p_out_w", "P_out (W)"),
    ] {
        if let Some(v) = r.get(k) {
            println!("  {label}: {v}");
        }
    }
    // Every object with conduction_w / switching_w is a switch position: one line each.
    fn walk(path: &str, v: &serde_json::Value) {
        if let Some(c) = v.get("conduction_w").and_then(|x| x.as_f64()) {
            let s = v.get("switching_w").and_then(|x| x.as_f64()).unwrap_or(0.0);
            println!("  {path:<22} P_cond = {c:9.4} W  P_sw = {s:9.4} W");
        } else if let Some(m) = v.as_object() {
            for (k, x) in m {
                if x.is_object() {
                    let p = if path.is_empty() {
                        k.clone()
                    } else {
                        format!("{path}/{k}")
                    };
                    walk(&p, x);
                }
            }
        }
    }
    walk("", &r);
    if let Some(c) = r.get("clamp_w").and_then(|x| x.as_f64()) {
        println!("  clamp loss: {c:.4} W");
    }
    println!(
        "  Total switch losses: {:.4} W",
        r["total_w"].as_f64().unwrap_or(f64::NAN)
    );
    if let Some(e) = r["efficiency_switches_only"].as_f64() {
        println!("  Efficiency (switches only): {:.4}", e);
    }
    for w in r["warnings"].as_array().into_iter().flatten() {
        println!("  Warning: {}", w.as_str().unwrap_or_default());
    }
    Ok(())
}

#[derive(Subcommand)]
enum Command {
    /// List the components in the built-in library.
    Components,
    /// Losses and junction temperatures of a synchronous buck converter.
    Buck {
        /// Input voltage in V.
        #[arg(long)]
        v_in: f64,
        /// Output voltage in V.
        #[arg(long)]
        v_out: f64,
        /// Output current in A.
        #[arg(long)]
        i_out: f64,
        /// Peak-to-peak inductor ripple current in A (default 0 unless `--l` is given).
        #[arg(long)]
        i_ripple: Option<f64>,
        /// Output inductance in H; the ripple follows from it (CCM). With `--i-ripple` both
        /// must agree (rel 1e-3).
        #[arg(long)]
        l: Option<f64>,
        /// Switching frequency in Hz.
        #[arg(long)]
        f_sw: f64,
        /// Component id of both switches (see `jouleon components`).
        #[arg(long, default_value = "example-si-100v")]
        part: String,
        /// Ambient temperature in °C.
        #[arg(long, default_value_t = 25.0)]
        t_ambient: f64,
        /// Case to ambient thermal resistance per switch in K/W.
        #[arg(long, default_value_t = 2.0)]
        r_th_ca: f64,
    },
    /// Mode-1 losses of a boost converter (inline example device, fixed junction temperature).
    Boost {
        /// Input voltage in V.
        #[arg(long)]
        v_in: f64,
        /// Output voltage in V (> input).
        #[arg(long)]
        v_out: f64,
        /// Output current in A.
        #[arg(long)]
        i_out: f64,
        /// Peak-to-peak CCM inductor ripple in A (default 0 unless `--l` is given).
        #[arg(long)]
        i_ripple: Option<f64>,
        /// Inductance in H; alternative to `--i-ripple`.
        #[arg(long)]
        l: Option<f64>,
        /// Switching frequency in Hz.
        #[arg(long)]
        f_sw: f64,
        /// Use a boost diode (DCM possible) instead of a synchronous MOSFET.
        #[arg(long)]
        diode: bool,
        #[command(flatten)]
        dev: DeviceArgs,
        /// Print the tool result as JSON.
        #[arg(long)]
        json: bool,
    },
    /// Mode-1 losses of a dual active bridge with single phase shift.
    Dab {
        /// Primary DC voltage in V.
        #[arg(long)]
        v_in: f64,
        /// Secondary DC voltage in V.
        #[arg(long)]
        v_out: f64,
        /// Turns ratio N_p/N_s.
        #[arg(long)]
        n: f64,
        /// Series inductance referred to the primary in H.
        #[arg(long)]
        l_s: f64,
        /// Phase shift in rad (positive: primary to secondary).
        #[arg(long, allow_hyphen_values = true)]
        phase_shift: f64,
        /// Switching frequency in Hz.
        #[arg(long)]
        f_sw: f64,
        #[command(flatten)]
        dev: DeviceArgs,
        /// Print the tool result as JSON.
        #[arg(long)]
        json: bool,
    },
    /// Mode-1 losses of an isolated phase-shifted full bridge.
    FullBridge {
        /// Input voltage in V.
        #[arg(long)]
        v_in: f64,
        /// Output voltage in V.
        #[arg(long)]
        v_out: f64,
        /// Output current in A.
        #[arg(long)]
        i_out: f64,
        /// Turns ratio N_p/N_s.
        #[arg(long)]
        n: f64,
        /// Leakage inductance referred to the primary in H.
        #[arg(long, default_value_t = 0.0)]
        l_lk: f64,
        /// Peak-to-peak output inductor ripple in A.
        #[arg(long)]
        i_ripple: f64,
        /// Switching frequency of each leg in Hz.
        #[arg(long)]
        f_sw: f64,
        /// Synchronous MOSFET rectifier instead of diodes.
        #[arg(long)]
        sync_rectifier: bool,
        #[command(flatten)]
        dev: DeviceArgs,
        /// Print the tool result as JSON.
        #[arg(long)]
        json: bool,
    },
    /// Mode-1 losses of a flyback converter (CCM or DCM, optional RCD clamp).
    Flyback {
        /// Input voltage in V.
        #[arg(long)]
        v_in: f64,
        /// Output voltage in V.
        #[arg(long)]
        v_out: f64,
        /// Output current in A.
        #[arg(long)]
        i_out: f64,
        /// Turns ratio N_p/N_s.
        #[arg(long)]
        n: f64,
        /// Magnetizing inductance referred to the primary in H.
        #[arg(long)]
        l_m: f64,
        /// Leakage inductance referred to the primary in H.
        #[arg(long, default_value_t = 0.0)]
        l_lk: f64,
        /// RCD clamp voltage in V (needed with `--l-lk`).
        #[arg(long, default_value_t = 0.0)]
        v_clamp: f64,
        /// Energy-equivalent output capacitance of the switch in F (0: no capacitive turn-on loss).
        #[arg(long, default_value_t = 0.0)]
        c_oss: f64,
        /// Switching frequency in Hz.
        #[arg(long)]
        f_sw: f64,
        /// Synchronous MOSFET rectifier instead of a diode.
        #[arg(long)]
        sync_rectifier: bool,
        #[command(flatten)]
        dev: DeviceArgs,
        /// Print the tool result as JSON.
        #[arg(long)]
        json: bool,
    },
    /// Mode-1 losses of a push-pull converter with centre-tapped secondary.
    PushPull {
        /// Input voltage in V.
        #[arg(long)]
        v_in: f64,
        /// Output voltage in V.
        #[arg(long)]
        v_out: f64,
        /// Output current in A.
        #[arg(long)]
        i_out: f64,
        /// Turns ratio N_p/N_s of one half winding.
        #[arg(long)]
        n: f64,
        /// Peak-to-peak output inductor ripple in A.
        #[arg(long)]
        i_ripple: f64,
        /// Switching frequency of each switch in Hz.
        #[arg(long)]
        f_sw: f64,
        /// Leakage inductance of the transformer in H, referred to one primary half. It lowers the
        /// turn-on energy of the switches. Default: a value assumed from the output inductor.
        #[arg(long)]
        l_lk: Option<f64>,
        /// Synchronous MOSFET rectifier instead of diodes.
        #[arg(long)]
        sync_rectifier: bool,
        #[command(flatten)]
        dev: DeviceArgs,
        /// Print the tool result as JSON.
        #[arg(long)]
        json: bool,
    },
    /// Mode-1 losses of a symmetric bidirectional CLLC resonant converter.
    Cllc {
        /// Primary DC voltage in V.
        #[arg(long)]
        v_in: f64,
        /// Secondary DC voltage in V.
        #[arg(long)]
        v_out: f64,
        /// Turns ratio N_p/N_s.
        #[arg(long)]
        n: f64,
        /// Primary resonant inductance in H.
        #[arg(long)]
        l_r1: f64,
        /// Primary resonant capacitance in F.
        #[arg(long)]
        c_r1: f64,
        /// Secondary resonant inductance in H (secondary side).
        #[arg(long)]
        l_r2: f64,
        /// Secondary resonant capacitance in F (secondary side).
        #[arg(long)]
        c_r2: f64,
        /// Magnetizing inductance referred to the primary in H.
        #[arg(long)]
        l_m: f64,
        /// Switching frequency in Hz (sets the power).
        #[arg(long)]
        f_sw: f64,
        /// Power flow direction.
        #[arg(long, value_enum, default_value_t = Direction::Forward)]
        direction: Direction,
        /// Steady state: exact circuit with R_DS(on), or the first-harmonic approximation.
        #[arg(long, value_enum, default_value_t = ResonantMethod::Exact)]
        method: ResonantMethod,
        #[command(flatten)]
        dev: DeviceArgs,
        /// Print the tool result as JSON.
        #[arg(long)]
        json: bool,
    },
    /// Mode-1 losses of a bidirectional CLL resonant converter.
    BidirectionalCll {
        /// Primary DC voltage in V.
        #[arg(long)]
        v_in: f64,
        /// Secondary DC voltage in V.
        #[arg(long)]
        v_out: f64,
        /// Turns ratio N_p/N_s.
        #[arg(long)]
        n: f64,
        /// Series resonant capacitance in F (primary side).
        #[arg(long)]
        c_s: f64,
        /// Series resonant inductance in H (primary side).
        #[arg(long)]
        l_s: f64,
        /// Parallel (magnetizing) inductance referred to the primary in H.
        #[arg(long)]
        l_p: f64,
        /// Switching frequency in Hz (sets the power).
        #[arg(long)]
        f_sw: f64,
        /// Power flow direction.
        #[arg(long, value_enum, default_value_t = Direction::Forward)]
        direction: Direction,
        /// Steady state: exact circuit with R_DS(on), or the first-harmonic approximation.
        #[arg(long, value_enum, default_value_t = ResonantMethod::Exact)]
        method: ResonantMethod,
        #[command(flatten)]
        dev: DeviceArgs,
        /// Print the tool result as JSON.
        #[arg(long)]
        json: bool,
    },
    /// Run the reference cases (`case.json` files) below a directory.
    ///
    /// Exit code 0 if all active cases pass, 1 if any case fails or none is found, 2 if the
    /// directory cannot be read. Pending cases are reported as skipped.
    Check {
        /// Directory to search recursively for `case.json`, e.g. `tests/reference`.
        dir: PathBuf,
        /// Print the report as JSON instead of text.
        #[arg(long)]
        json: bool,
    },
    /// Circuit simulation (modes 2 and 3) from a JSON input file; prints the JSON result.
    ///
    /// The file holds the arguments of the tool `transient_simulate` (time-domain run of a
    /// netlist) or, with `--periodic`, of `periodic_steady_state` (converter template); see
    /// `jouleon mcp` / the tool schemas for the fields. All values in SI units. Exit code 0 ok,
    /// 2 for an unreadable file or invalid input.
    Transient {
        /// JSON input file, `-` for stdin.
        input: PathBuf,
        /// Run `periodic_steady_state` instead of `transient_simulate`.
        #[arg(long)]
        periodic: bool,
        /// Print compact JSON (one line) instead of pretty-printed JSON.
        #[arg(long)]
        compact: bool,
        /// Add `compute_time_s` (s): the wall time of the solver call alone, without process
        /// start, reading and parsing the file or printing (for benchmarks).
        #[arg(long)]
        timing: bool,
    },
    /// Inductor / transformer core and winding losses from a JSON input file.
    ///
    /// The file holds the arguments of the tool `magnetics_losses` (`core` with Steinmetz
    /// parameters, V_e and the flux waveform; `winding` with R_dc,20, conductor, temperature,
    /// F_R model and current); see `jouleon mcp` / the tool schemas for the fields. All values
    /// in SI units, temperatures in °C. Prints a summary, or the tool result with `--json`.
    /// Exit code 0 ok, 2 for an unreadable file or invalid input.
    ///
    /// A Jouleon project file (`.jouleon`, a JSON object with `format_version`) runs the tool
    /// `magnetics_design` on its buck inductor (`study.inductor.design`) instead: the
    /// evaluation of the design, or with `--l-target` a turns / air-gap proposal (nothing is
    /// changed).
    Magnetics {
        /// JSON input file, `-` for stdin.
        input: PathBuf,
        /// Print the tool result as JSON instead of the summary.
        #[arg(long)]
        json: bool,
        /// Project input only: target inductance in H for a turns / air-gap proposal.
        #[arg(long)]
        l_target: Option<f64>,
        /// Project input only: evaluate its `transformer` section (tool `transformer_design`)
        /// instead of the buck inductor. A file that is a transformer section itself (a JSON
        /// object with `windings`) is evaluated without this flag.
        #[arg(long)]
        transformer: bool,
    },
    /// Simulation mode 4: junction temperatures of a project over its load profile (drive
    /// cycle), tool `load_profile_simulate`.
    ///
    /// Prints per device T_j,max / T_j,min in °C, the largest rainflow ΔT_j in K and the loss
    /// energy in J, or the tool result with `--json`. Exit code 0 ok, 2 for an unreadable file
    /// or invalid input.
    Mission {
        /// Project file (`.jouleon`, format version 8), `-` for stdin.
        input: PathBuf,
        /// CSV load profile (`time [s];load_current [A];…`) replacing the project's profile.
        #[arg(long)]
        csv: Option<PathBuf>,
        /// Points per returned time series (count; `--json`), 0 = none.
        #[arg(long, default_value_t = 400)]
        max_points: usize,
        /// Print the tool result as JSON instead of the summary.
        #[arg(long)]
        json: bool,
        /// Rainflow hysteresis gate in K (reversals smaller than this are filtered).
        #[arg(long)]
        hysteresis: Option<f64>,
        /// Lifetime model of the semiconductors: `lesit` (published coefficients) or
        /// `bayerer` (needs `--t-on`, `--i-bond`, `--v-block`, `--d-bond`).
        #[arg(long)]
        lifetime: Option<String>,
        /// Bayerer: heating time per cycle in s.
        #[arg(long)]
        t_on: Option<f64>,
        /// Bayerer: current per bond wire in A.
        #[arg(long)]
        i_bond: Option<f64>,
        /// Bayerer: blocking voltage class in V.
        #[arg(long)]
        v_block: Option<f64>,
        /// Bayerer: bond wire diameter in m.
        #[arg(long)]
        d_bond: Option<f64>,
    },
    /// Optimizer or grid sweep of a project with its `optimizer` section, tool
    /// `optimize_design`.
    ///
    /// The result is a proposal: the project file is not changed. With `--surrogate` a
    /// surrogate model proposes where the kernel (a project run) evaluates; every printed
    /// result is a kernel run, the surrogate's estimates are shown next to the kernel values.
    /// Exit code 0 ok, 2 for an unreadable file or invalid input.
    Optimize {
        /// Project file (`.jouleon`, format version 8), `-` for stdin.
        input: PathBuf,
        /// Grid sweep instead of the optimizer.
        #[arg(long)]
        sweep: bool,
        /// Sweep: values per axis (count, 2 to 101).
        #[arg(long, default_value_t = 11)]
        points: usize,
        /// Sweep: logarithmic spacing (bounds > 0).
        #[arg(long)]
        log: bool,
        /// Sweep: extra outputs per point, comma separated (total_loss W, efficiency 1,
        /// p_out W, t_j_max °C, t_sink °C, loss:<device> W, t_j:<device> °C, or all).
        #[arg(long, value_delimiter = ',')]
        outputs: Vec<String>,
        /// Surrogate-assisted optimisation (1 to 6 parameters): Latin hypercube start sample,
        /// then rounds of surrogate fit and kernel checks (docs/surrogate.md).
        #[arg(long, conflicts_with = "sweep")]
        surrogate: bool,
        /// Surrogate model (default rbf).
        #[arg(long, value_enum, requires = "surrogate")]
        surrogate_model: Option<SurrogateModel>,
        /// Surrogate: largest number of fit and kernel-check rounds (count, 1 to 20, default 5).
        #[arg(long, requires = "surrogate")]
        max_rounds: Option<usize>,
        /// Print the tool result as JSON instead of the summary.
        #[arg(long)]
        json: bool,
    },
    /// Schematic files of the schematic editor (`*.jsch.json`), tools `schematic_to_netlist`
    /// and `schematic_simulate`.
    ///
    /// Default: print the SPICE netlist of the schematic. `--from-spice`: read a SPICE
    /// netlist and print the automatically placed schematic. `--simulate OPTIONS`: simulate
    /// the schematic with the `transient_simulate` options of the JSON file (t_stop, dt_max,
    /// sample_times or sample_grid, probes, max_points; SI units) and print the JSON result. Exit code 0 ok,
    /// 2 for an unreadable file or invalid input.
    Schematic {
        /// Schematic file (or SPICE netlist with `--from-spice`), `-` for stdin.
        input: PathBuf,
        /// The input is a SPICE netlist.
        #[arg(long, conflicts_with = "simulate")]
        from_spice: bool,
        /// JSON file with the simulation options.
        #[arg(long)]
        simulate: Option<PathBuf>,
        /// Print the tool result as JSON instead of the netlist.
        #[arg(long)]
        json: bool,
        /// With `--simulate`: add `compute_time_s` (s), the wall time of the simulation call
        /// alone (schematic to netlist and transient run), without process start, file I/O or
        /// printing (for benchmarks).
        #[arg(long, requires = "simulate")]
        timing: bool,
    },
    /// 2D field solver run from a JSON input file; prints the JSON result.
    ///
    /// `thermal` runs the tool `field2d_thermal` (steady-state heat conduction of a template,
    /// a custom model or a Gmsh mesh, optionally heated by a current with sigma(T)),
    /// `transient` runs `field2d_transient` (transient magnetic field of a winding, current
    /// driven or a voltage step in series with a resistor). The file holds the tool arguments;
    /// see `jouleon mcp` / the tool schemas for the fields. With `--msh FILE` the text of a
    /// Gmsh `.msh` file is put into the argument `msh` (thermal, template msh). All values in
    /// SI units, temperatures in °C. Prints a summary line on stderr and the JSON result on
    /// stdout. Exit code 0 ok, 2 for an unreadable file or invalid input.
    Field2d {
        /// Which field run: thermal or transient.
        #[arg(value_enum)]
        kind: Field2dKind,
        /// JSON input file, `-` for stdin.
        input: PathBuf,
        /// Gmsh `.msh` file whose text becomes the argument `msh`.
        #[arg(long)]
        msh: Option<PathBuf>,
        /// Print compact JSON (one line) instead of pretty-printed JSON.
        #[arg(long)]
        compact: bool,
    },
    /// Chat with the built-in assistant, or score a model against the example prompts.
    ///
    /// The model calls Jouleon's tools and never computes numbers itself; numbers in an answer
    /// that no tool result or your message supports are marked as unverified. Backends:
    /// `--model file.gguf` (local, build feature `local`) or `--cloud --i-consent-to-cloud`
    /// (opt-in, build feature `cloud`, ANTHROPIC_API_KEY). Exit code 0 ok, 1 eval failure or
    /// backend error, 2 usage error.
    Assistant(assistant::AssistantArgs),
    /// Readable changes between two versions of a project, library part or workspace manifest
    /// file (`f_sw: 200 kHz → 250 kHz`).
    Diff(vcs::DiffArgs),
    /// Three-way merge of a project, library part or workspace manifest file by meaning; also a
    /// Git merge driver (`git config merge.jouleon.driver "jouleon merge %O %A %B --path %P"`).
    /// Exit code 0 merged, 1 conflicts (listed on stderr, OURS unchanged).
    Merge(vcs::MergeArgs),
    /// Run the MCP server on stdin/stdout (for Claude Desktop, Claude Code, IDEs).
    ///
    /// With `--http`, serve MCP over Streamable HTTP on `http://<bind>:<port>/mcp` instead.
    Mcp {
        /// Serve over Streamable HTTP instead of stdio.
        #[arg(long)]
        http: bool,
        /// TCP port for `--http` (0 picks a free port).
        #[arg(long, default_value_t = jouleon_mcp::http::DEFAULT_PORT, requires = "http")]
        port: u16,
        /// IP address to bind for `--http`. Anything other than loopback exposes the server to
        /// the network (still behind the token).
        #[arg(long, default_value = "127.0.0.1", requires = "http")]
        bind: IpAddr,
        /// Bearer token for `--http`: clients must send `Authorization: Bearer <token>`
        /// (16 to 256 visible ASCII characters). Default: the environment variable
        /// JOULEON_MCP_TOKEN, else a new random token printed to stderr at start. Prefer the
        /// variable: other users of the machine can see the arguments of a running program.
        #[arg(long, requires = "http", conflicts_with = "no_token")]
        token: Option<String>,
        /// Serve `--http` without a token (any local process can call the tools). Only with a
        /// loopback `--bind`.
        #[arg(long, requires = "http")]
        no_token: bool,
        /// Directory whose `*.jouleon` files are offered read-only as MCP resources
        /// `jouleon://project/{name}` and `jouleon://project/{name}/result`.
        #[arg(long)]
        project_dir: Option<PathBuf>,
    },
}

/// Surrogate model of `jouleon optimize --surrogate`.
#[derive(Clone, Copy, clap::ValueEnum)]
enum SurrogateModel {
    /// Cubic radial basis functions with linear tail (fast, the default).
    Rbf,
    /// Ensemble of 5 small neural networks (slower).
    Mlp,
}

impl SurrogateModel {
    fn as_str(self) -> &'static str {
        match self {
            SurrogateModel::Rbf => "rbf",
            SurrogateModel::Mlp => "mlp",
        }
    }
}

/// Field runs of `jouleon field2d`.
#[derive(Clone, Copy, clap::ValueEnum)]
enum Field2dKind {
    /// `field2d_thermal`.
    Thermal,
    /// `field2d_transient`.
    Transient,
}

impl Field2dKind {
    fn tool(self) -> &'static str {
        match self {
            Field2dKind::Thermal => "field2d_thermal",
            Field2dKind::Transient => "field2d_transient",
        }
    }
}

/// Runs `jouleon field2d` and returns the process exit code (0 ok, 2 usage error).
fn field2d(kind: Field2dKind, input: &Path, msh: Option<&Path>, compact: bool) -> u8 {
    let Some(mut args) = read_json(input) else {
        return 2;
    };
    if let Some(path) = msh {
        let text = match std::fs::read_to_string(path) {
            Ok(t) => t,
            Err(e) => {
                eprintln!("error: cannot read {}: {e}", path.display());
                return 2;
            }
        };
        match args.as_object_mut() {
            Some(o) => {
                o.insert("msh".into(), serde_json::Value::String(text));
            }
            None => {
                eprintln!("error: {} must hold a JSON object", input.display());
                return 2;
            }
        }
    }
    let tool = kind.tool();
    match jouleon_ai::tools::call(tool, &args) {
        Ok(r) => {
            eprint!("{}", field2d_summary(kind, &r));
            if compact {
                println!("{r}");
            } else {
                println!("{r:#}");
            }
            0
        }
        Err(e) => {
            eprintln!("error: {tool}: {e}");
            2
        }
    }
}

/// One-line summary of a field2d result (values printed, never computed).
fn field2d_summary(kind: Field2dKind, r: &serde_json::Value) -> String {
    let num = |v: &serde_json::Value| v.as_f64().unwrap_or(f64::NAN);
    match kind {
        Field2dKind::Thermal => format!(
            "T_max = {:.6} °C  T_min = {:.6} °C  heat = {:.6e} W/m  ({} triangles)\n",
            num(&r["t_max_c"]),
            num(&r["t_min_c"]),
            num(&r["source_w_per_m"]),
            r["triangles"]
        ),
        Field2dKind::Transient => format!(
            "{} steps of {:.6e} s: i_end = {:.6e} A  v_end = {:.6e} V  W_end = {:.6e} J  ({} \
             triangles)\n",
            r["steps"],
            num(&r["h_s"]),
            num(&r["i_end_a"]),
            num(&r["v_end_v"]),
            num(&r["w_end_j"]),
            r["triangles"]
        ),
    }
}

/// Builds the MCP server, with the project directory if one is given.
fn mcp_server(project_dir: Option<&Path>) -> Result<jouleon_mcp::JouleonServer, String> {
    match project_dir {
        None => Ok(jouleon_mcp::JouleonServer::new()),
        Some(dir) => jouleon_mcp::JouleonServer::with_project_dir(dir)
            .map_err(|e| format!("invalid --project-dir {}: {e}", dir.display())),
    }
}

/// Environment variable with the bearer token of `jouleon mcp --http`.
const MCP_TOKEN_ENV: &str = "JOULEON_MCP_TOKEN";

/// The bearer token of `jouleon mcp --http` (#214): `--token`, else [`MCP_TOKEN_ENV`], else a
/// new random token, which is printed to stderr; `None` with `--no-token`.
///
/// # Errors
///
/// A usage message for an invalid token or `--no-token` with a non-loopback bind.
fn mcp_token(
    token: Option<String>,
    no_token: bool,
    bind: IpAddr,
) -> Result<Option<String>, String> {
    if no_token {
        if !bind.is_loopback() {
            return Err(format!(
                "--no-token is only allowed with a loopback --bind, not {bind}"
            ));
        }
        eprintln!(
            "warning: the MCP server runs without a token; any local process can call its tools."
        );
        return Ok(None);
    }
    let given = token.or_else(|| {
        std::env::var(MCP_TOKEN_ENV)
            .ok()
            .filter(|t| !t.trim().is_empty())
    });
    if let Some(t) = given {
        jouleon_mcp::validate_token(&t)?;
        return Ok(Some(t));
    }
    let t = jouleon_mcp::generate_token().map_err(|e| format!("cannot create a token: {e}"))?;
    eprintln!("MCP token (clients send \"Authorization: Bearer <token>\"): {t}");
    eprintln!(
        "  claude mcp add --transport http jouleon http://<address>/mcp --header \
         \"Authorization: Bearer {t}\""
    );
    eprintln!("  Set {MCP_TOKEN_ENV} to keep the same token across restarts.");
    Ok(Some(t))
}

/// Starts the MCP server over Streamable HTTP; warns on stderr for a non-loopback bind.
fn mcp_http(
    server: jouleon_mcp::JouleonServer,
    bind: IpAddr,
    port: u16,
    token: Option<String>,
) -> std::io::Result<()> {
    if !bind.is_loopback() {
        eprintln!(
            "warning: binding the MCP server to {bind}, which is not a loopback address. \
             Anyone who can reach this address and knows the token can call its tools, and \
             the token travels unencrypted (plain HTTP). Use --bind 127.0.0.1 unless remote \
             access is intended."
        );
    }
    jouleon_mcp::serve_http_auth(server, SocketAddr::new(bind, port), token)
}

/// Runs `jouleon check` and returns the process exit code (0 ok, 1 check failure, 2 usage error).
fn check(dir: &Path, json: bool) -> u8 {
    let report = match jouleon_ai::reference::run_dir(dir) {
        Ok(r) => r,
        Err(e) => {
            eprintln!("error: cannot read {}: {e}", dir.display());
            return 2;
        }
    };
    if json {
        println!("{:#}", report.to_json());
    } else {
        print!("{}", report.to_text());
    }
    if report.ok() {
        0
    } else {
        1
    }
}

/// Reads the JSON input file (`-` = stdin); prints the error and returns `None` on failure.
fn read_json(input: &Path) -> Option<serde_json::Value> {
    let text = if input == Path::new("-") {
        let mut s = String::new();
        std::io::Read::read_to_string(&mut std::io::stdin(), &mut s).map(|_| s)
    } else {
        std::fs::read_to_string(input)
    };
    let text = match text {
        Ok(t) => t,
        Err(e) => {
            eprintln!("error: cannot read {}: {e}", input.display());
            return None;
        }
    };
    match serde_json::from_str(&text) {
        Ok(v) => Some(v),
        Err(e) => {
            eprintln!("error: {} is not valid JSON: {e}", input.display());
            None
        }
    }
}

/// Calls the shared tool `tool` and measures the wall time of the call in s. With `timing`,
/// the time is added to an object result as `compute_time_s` (s), like the app's
/// `compute_time_s` (`jouleon-ffi`, repo jouleon-app): it covers the tool call (input
/// conversion, solve, result building) but not process start, file reading, JSON parsing of
/// the file or printing. The tool descriptions, which the first call of a process builds, are
/// not part of it either.
pub(crate) fn call_timed(
    tool: &str,
    args: &serde_json::Value,
    timing: bool,
) -> Result<serde_json::Value, String> {
    if timing {
        let _ = jouleon_ai::tools::call("list_components", &serde_json::Value::Null);
    }
    let t0 = std::time::Instant::now();
    let mut r = jouleon_ai::tools::call(tool, args).map_err(|e| e.to_string())?;
    let dt = t0.elapsed().as_secs_f64();
    if timing {
        if let Some(o) = r.as_object_mut() {
            o.insert("compute_time_s".into(), serde_json::json!(dt));
        }
    }
    Ok(r)
}

/// Runs `jouleon transient` and returns the process exit code (0 ok, 2 usage error).
fn transient(input: &Path, periodic: bool, compact: bool, timing: bool) -> u8 {
    let Some(args) = read_json(input) else {
        return 2;
    };
    let tool = if periodic {
        "periodic_steady_state"
    } else {
        "transient_simulate"
    };
    match call_timed(tool, &args, timing) {
        Ok(r) if compact => {
            println!("{r}");
            0
        }
        Ok(r) => {
            println!("{r:#}");
            0
        }
        Err(e) => {
            eprintln!("error: {tool}: {e}");
            2
        }
    }
}

/// Runs `jouleon magnetics` and returns the process exit code (0 ok, 2 usage error).
fn magnetics(input: &Path, json: bool, l_target: Option<f64>, transformer: bool) -> u8 {
    let Some(args) = read_json(input) else {
        return 2;
    };
    if transformer || args.get("windings").is_some() {
        if l_target.is_some() {
            eprintln!("error: --l-target applies to a buck inductor, not to a transformer");
            return 2;
        }
        let a = if args.get("format_version").is_some() {
            serde_json::json!({ "project": args })
        } else if transformer {
            eprintln!("error: --transformer needs a Jouleon project file as input");
            return 2;
        } else {
            serde_json::json!({ "transformer": args })
        };
        return v2::transformer(a, json);
    }
    if args.get("format_version").is_some() {
        return v2::magnetics_design(args, l_target, json);
    }
    if l_target.is_some() {
        eprintln!("error: --l-target needs a Jouleon project file as input");
        return 2;
    }
    match jouleon_ai::tools::call("magnetics_losses", &args) {
        Ok(r) if json => {
            println!("{r:#}");
            0
        }
        Ok(r) => {
            print!("{}", magnetics_summary(&r));
            0
        }
        Err(e) => {
            eprintln!("error: magnetics_losses: {e}");
            2
        }
    }
}

/// Human-readable summary of a `magnetics_losses` result (values printed, never computed).
fn magnetics_summary(r: &serde_json::Value) -> String {
    use std::fmt::Write;
    let num = |v: &serde_json::Value| v.as_f64().unwrap_or(f64::NAN);
    let mut s = String::new();
    if let Some(c) = r.get("core") {
        let _ = writeln!(
            s,
            "Core:    P_v = {:.6e} W/m³  P_core = {:.6} W  (k_i = {:.6e})",
            num(&c["p_v_w_per_m3"]),
            num(&c["p_core_w"]),
            num(&c["k_i"])
        );
    }
    if let Some(w) = r.get("winding") {
        let _ = writeln!(
            s,
            "Winding: R_dc = {:.6e} Ω at {} °C",
            num(&w["r_dc_ohm"]),
            num(&w["t_winding_c"])
        );
        if w.get("p_winding_w").is_some() {
            let _ = writeln!(
                s,
                "         I_rms = {:.6} A  P_dc = {:.6} W  P_ac = {:.6} W  P_winding = {:.6} W",
                num(&w["i_rms_a"]),
                num(&w["p_dc_w"]),
                num(&w["p_ac_w"]),
                num(&w["p_winding_w"])
            );
        }
        for p in w["r_ac"].as_array().into_iter().flatten() {
            let _ = writeln!(
                s,
                "         f = {:.6e} Hz  F_R = {:.6}  R_ac = {:.6e} Ω",
                num(&p["f_hz"]),
                num(&p["f_r"]),
                num(&p["r_ac_ohm"])
            );
        }
    }
    let _ = writeln!(s, "Total:   {:.6} W", num(&r["total_w"]));
    for w in r["warnings"].as_array().into_iter().flatten() {
        let _ = writeln!(s, "warning: {}", w.as_str().unwrap_or_default());
    }
    s
}

/// Stack size of the thread that parses and runs the command (bytes). Argument parsing and the
/// command dispatch have large frames in debug builds (every subcommand's fields and locals);
/// Windows' 1 MiB main-thread stack overflows there, so the work runs on a thread with an
/// explicit stack.
const MAIN_STACK_BYTES: usize = 64 * 1024 * 1024;

fn main() -> Result<ExitCode, Box<dyn std::error::Error>> {
    // Parsing runs on the worker too: clap's derived parser for the many subcommands also
    // needs more than Windows' 1 MiB in debug builds.
    let worker = std::thread::Builder::new()
        .name("jouleon".into())
        .stack_size(MAIN_STACK_BYTES)
        .spawn(|| run(Cli::parse()).map_err(|e| e.to_string()))?;
    match worker.join() {
        Ok(r) => r.map_err(Into::into),
        Err(panic) => std::panic::resume_unwind(panic),
    }
}

fn run(cli: Cli) -> Result<ExitCode, Box<dyn std::error::Error>> {
    match cli.command {
        Command::Diff(a) => return vcs::diff(&a).map_err(Into::into),
        Command::Merge(a) => return vcs::merge(&a).map_err(Into::into),
        Command::Components => {
            for s in jouleon_library::builtin() {
                println!("{:<20} {:<12} {}", s.id, s.technology, s.description);
            }
        }
        Command::Buck {
            v_in,
            v_out,
            i_out,
            i_ripple,
            l,
            f_sw,
            part,
            t_ambient,
            r_th_ca,
        } => {
            let s = jouleon_library::find(&part).ok_or(format!("unknown component: {part}"))?;
            let ripple_assumed = l.is_none() && i_ripple.is_none();
            let i_ripple = if l.is_none() {
                i_ripple.or(Some(0.0))
            } else {
                i_ripple
            };
            let op = jouleon_core::topology::BuckOperatingPoint::from_ripple_or_inductance(
                v_in, v_out, i_out, f_sw, i_ripple, l,
            )?;
            let r_th = s.z_th_jc.r_th() + r_th_ca;
            let r = op.losses_coupled(&s.electrical, &s.electrical, (r_th, r_th), t_ambient)?;
            println!(
                "Buck {v_in} V → {v_out} V, {i_out} A, {:.0} kHz, D = {:.3}, ΔI = {:.3} A",
                f_sw / 1e3,
                op.duty(),
                op.i_ripple
            );
            println!(
                "  High side: P_cond = {:7.3} W  P_sw = {:7.3} W  T_j = {:6.1} °C",
                r.losses.high_side.conduction, r.losses.high_side.switching, r.t_j_high_side
            );
            println!(
                "  Low side:  P_cond = {:7.3} W  P_sw = {:7.3} W  T_j = {:6.1} °C",
                r.losses.low_side.conduction, r.losses.low_side.switching, r.t_j_low_side
            );
            println!("  Total switch losses: {:.3} W", r.losses.total());
            if ripple_assumed {
                println!(
                    "  Warning: neither --l nor --i-ripple given: i_ripple = 0 A assumed \
                     (ideal DC inductor current)"
                );
            }
            for w in op.model_warnings()? {
                println!("  Warning: {}", jouleon_ai::loss_warning_message(&w));
            }
            if let Some(t_j_max) = s.t_j_max {
                for t_j in [r.t_j_high_side, r.t_j_low_side] {
                    if let Some(w) =
                        jouleon_core::losses::junction_temperature_warning(t_j, t_j_max)?
                    {
                        println!("  Warning: {}", jouleon_ai::loss_warning_message(&w));
                    }
                }
            }
        }
        Command::Boost {
            v_in,
            v_out,
            i_out,
            i_ripple,
            l,
            f_sw,
            diode,
            dev,
            json,
        } => {
            let mut a = serde_json::json!({ "v_in": v_in, "v_out": v_out, "i_out": i_out,
                "f_sw": f_sw, "low_side_device": dev.mosfet(), "t_j": dev.t_j });
            if let Some(x) = i_ripple {
                a["i_ripple"] = x.into();
            }
            if let Some(x) = l {
                a["l"] = x.into();
            }
            if diode {
                a["high_side_diode"] = dev.diode();
            } else {
                a["high_side_device"] = dev.mosfet();
            }
            run_topology(
                &format!(
                    "Boost {v_in} V -> {v_out} V, {i_out} A, {:.0} kHz",
                    f_sw / 1e3
                ),
                "boost_losses",
                a,
                json,
                &dev,
            )?;
        }
        Command::Dab {
            v_in,
            v_out,
            n,
            l_s,
            phase_shift,
            f_sw,
            dev,
            json,
        } => {
            let a = serde_json::json!({ "v_in": v_in, "v_out": v_out, "n": n, "l_s": l_s,
                "phase_shift": phase_shift, "f_sw": f_sw, "primary_device": dev.mosfet(),
                "secondary_device": dev.mosfet(), "t_j": dev.t_j });
            run_topology(
                &format!(
                    "DAB {v_in} V / {v_out} V, phi = {phase_shift} rad, {:.0} kHz",
                    f_sw / 1e3
                ),
                "dab_losses",
                a,
                json,
                &dev,
            )?;
        }
        Command::FullBridge {
            v_in,
            v_out,
            i_out,
            n,
            l_lk,
            i_ripple,
            f_sw,
            sync_rectifier,
            dev,
            json,
        } => {
            let mut a = serde_json::json!({ "v_in": v_in, "v_out": v_out, "i_out": i_out, "n": n,
                "l_lk": l_lk, "i_ripple": i_ripple, "f_sw": f_sw,
                "primary_device": dev.mosfet(), "t_j": dev.t_j });
            dev.rectifier(&mut a, "rectifier", sync_rectifier);
            run_topology(
                &format!(
                    "Phase-shifted full bridge {v_in} V -> {v_out} V, {i_out} A, {:.0} kHz",
                    f_sw / 1e3
                ),
                "full_bridge_losses",
                a,
                json,
                &dev,
            )?;
        }
        Command::Flyback {
            v_in,
            v_out,
            i_out,
            n,
            l_m,
            l_lk,
            v_clamp,
            c_oss,
            f_sw,
            sync_rectifier,
            dev,
            json,
        } => {
            let mut a = serde_json::json!({ "v_in": v_in, "v_out": v_out, "i_out": i_out, "n": n,
                "l_m": l_m, "l_lk": l_lk, "v_clamp": v_clamp, "c_oss": c_oss,
                "f_sw": f_sw,
                "switch_device": dev.mosfet(), "t_j": dev.t_j });
            dev.rectifier(&mut a, "rectifier", sync_rectifier);
            run_topology(
                &format!(
                    "Flyback {v_in} V -> {v_out} V, {i_out} A, {:.0} kHz",
                    f_sw / 1e3
                ),
                "flyback_losses",
                a,
                json,
                &dev,
            )?;
        }
        Command::PushPull {
            v_in,
            v_out,
            i_out,
            n,
            i_ripple,
            f_sw,
            l_lk,
            sync_rectifier,
            dev,
            json,
        } => {
            let mut a = serde_json::json!({ "v_in": v_in, "v_out": v_out, "i_out": i_out, "n": n,
                "i_ripple": i_ripple, "f_sw": f_sw, "switches_device": dev.mosfet(), "t_j": dev.t_j });
            if let Some(l_lk) = l_lk {
                a["l_lk"] = l_lk.into();
            }
            dev.rectifier(&mut a, "rectifier", sync_rectifier);
            run_topology(
                &format!(
                    "Push-pull {v_in} V -> {v_out} V, {i_out} A, {:.0} kHz",
                    f_sw / 1e3
                ),
                "push_pull_losses",
                a,
                json,
                &dev,
            )?;
        }
        Command::Cllc {
            v_in,
            v_out,
            n,
            l_r1,
            c_r1,
            l_r2,
            c_r2,
            l_m,
            f_sw,
            direction,
            method,
            dev,
            json,
        } => {
            let a = serde_json::json!({ "v_in": v_in, "v_out": v_out, "n": n, "l_r1": l_r1,
                "c_r1": c_r1, "l_r2": l_r2, "c_r2": c_r2, "l_m": l_m, "f_sw": f_sw,
                "direction": direction.as_str(), "method": method.as_str(),
                "primary_device": dev.mosfet(), "secondary_device": dev.mosfet(),
                "t_j": dev.t_j });
            run_topology(
                &format!(
                    "CLLC {v_in} V / {v_out} V, {:.1} kHz, {}",
                    f_sw / 1e3,
                    direction.as_str()
                ),
                "cllc_losses",
                a,
                json,
                &dev,
            )?;
        }
        Command::BidirectionalCll {
            v_in,
            v_out,
            n,
            c_s,
            l_s,
            l_p,
            f_sw,
            direction,
            method,
            dev,
            json,
        } => {
            let a = serde_json::json!({ "v_in": v_in, "v_out": v_out, "n": n, "c_s": c_s,
                "l_s": l_s, "l_p": l_p, "f_sw": f_sw, "direction": direction.as_str(),
                "method": method.as_str(), "primary_device": dev.mosfet(),
                "secondary_device": dev.mosfet(),
                "t_j": dev.t_j });
            run_topology(
                &format!(
                    "Bidirectional CLL {v_in} V / {v_out} V, {:.1} kHz, {}",
                    f_sw / 1e3,
                    direction.as_str()
                ),
                "bidirectional_cll_losses",
                a,
                json,
                &dev,
            )?;
        }
        Command::Check { dir, json } => return Ok(ExitCode::from(check(&dir, json))),
        Command::Transient {
            input,
            periodic,
            compact,
            timing,
        } => return Ok(ExitCode::from(transient(&input, periodic, compact, timing))),
        Command::Magnetics {
            input,
            json,
            l_target,
            transformer,
        } => {
            return Ok(ExitCode::from(magnetics(
                &input,
                json,
                l_target,
                transformer,
            )))
        }
        Command::Mission {
            input,
            csv,
            max_points,
            json,
            hysteresis,
            lifetime,
            t_on,
            i_bond,
            v_block,
            d_bond,
        } => {
            let lifetime = match lifetime.as_deref() {
                None => None,
                Some("lesit") => Some(serde_json::json!({ "model": "lesit" })),
                Some("bayerer") => match (t_on, i_bond, v_block, d_bond) {
                    (Some(t_on), Some(i_bond), Some(v_block), Some(d_bond)) => {
                        Some(serde_json::json!({ "model": "bayerer", "t_on": t_on,
                            "i_bond": i_bond, "v_block": v_block, "d_bond": d_bond }))
                    }
                    _ => {
                        eprintln!(
                            "error: --lifetime bayerer needs --t-on, --i-bond, --v-block and --d-bond"
                        );
                        return Ok(ExitCode::from(2));
                    }
                },
                Some(other) => {
                    eprintln!("error: --lifetime must be lesit or bayerer, got {other:?}");
                    return Ok(ExitCode::from(2));
                }
            };
            return Ok(ExitCode::from(v2::mission(
                &input,
                csv.as_deref(),
                max_points,
                json,
                hysteresis,
                lifetime,
            )));
        }
        Command::Optimize {
            input,
            sweep,
            points,
            log,
            outputs,
            surrogate,
            surrogate_model,
            max_rounds,
            json,
        } => {
            let surrogate = surrogate.then(|| v2::Surrogate {
                model: surrogate_model.map(SurrogateModel::as_str),
                max_rounds,
            });
            return Ok(ExitCode::from(v2::optimize(
                &input, sweep, points, log, &outputs, surrogate, json,
            )));
        }
        Command::Schematic {
            input,
            from_spice,
            simulate,
            json,
            timing,
        } => {
            return Ok(ExitCode::from(v2::schematic(
                &input,
                from_spice,
                simulate.as_deref(),
                json,
                timing,
            )))
        }
        Command::Field2d {
            kind,
            input,
            msh,
            compact,
        } => {
            return Ok(ExitCode::from(field2d(
                kind,
                &input,
                msh.as_deref(),
                compact,
            )))
        }
        Command::Assistant(args) => return Ok(ExitCode::from(assistant::run(&args))),
        Command::Mcp {
            http,
            port,
            bind,
            token,
            no_token,
            project_dir,
        } => {
            let server = match mcp_server(project_dir.as_deref()) {
                Ok(s) => s,
                Err(e) => {
                    eprintln!("error: {e}");
                    return Ok(ExitCode::from(2));
                }
            };
            if http {
                let token = match mcp_token(token, no_token, bind) {
                    Ok(t) => t,
                    Err(e) => {
                        eprintln!("error: {e}");
                        return Ok(ExitCode::from(2));
                    }
                };
                mcp_http(server, bind, port, token)?
            } else {
                server.run_stdio()?
            }
        }
    }
    Ok(ExitCode::SUCCESS)
}
