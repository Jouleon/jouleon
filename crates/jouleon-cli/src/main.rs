//! `jouleon` command line.

use std::net::{IpAddr, SocketAddr};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

use clap::{Parser, Subcommand};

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
        /// Peak-to-peak inductor ripple current in A.
        #[arg(long, default_value_t = 0.0)]
        i_ripple: f64,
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
    },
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
        /// IP address to bind for `--http`. Anything other than loopback exposes the server,
        /// which has no authentication, to the network.
        #[arg(long, default_value = "127.0.0.1", requires = "http")]
        bind: IpAddr,
        /// Directory whose `*.jouleon` files are offered read-only as MCP resources
        /// `jouleon://project/{name}` and `jouleon://project/{name}/result`.
        #[arg(long)]
        project_dir: Option<PathBuf>,
    },
}

/// Builds the MCP server, with the project directory if one is given.
fn mcp_server(project_dir: Option<&Path>) -> Result<jouleon_mcp::JouleonServer, String> {
    match project_dir {
        None => Ok(jouleon_mcp::JouleonServer::new()),
        Some(dir) => jouleon_mcp::JouleonServer::with_project_dir(dir)
            .map_err(|e| format!("invalid --project-dir {}: {e}", dir.display())),
    }
}

/// Starts the MCP server over Streamable HTTP; warns on stderr for a non-loopback bind.
fn mcp_http(server: jouleon_mcp::JouleonServer, bind: IpAddr, port: u16) -> std::io::Result<()> {
    if !bind.is_loopback() {
        eprintln!(
            "warning: binding the MCP server to {bind}, which is not a loopback address. \
             The server has no authentication; anyone who can reach this address can call \
             its tools. Use --bind 127.0.0.1 unless remote access is intended."
        );
    }
    jouleon_mcp::serve_http_with(server, SocketAddr::new(bind, port))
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

/// Runs `jouleon transient` and returns the process exit code (0 ok, 2 usage error).
fn transient(input: &Path, periodic: bool, compact: bool) -> u8 {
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
            return 2;
        }
    };
    let args: serde_json::Value = match serde_json::from_str(&text) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("error: {} is not valid JSON: {e}", input.display());
            return 2;
        }
    };
    let tool = if periodic {
        "periodic_steady_state"
    } else {
        "transient_simulate"
    };
    match jouleon_ai::tools::call(tool, &args) {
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

fn main() -> Result<ExitCode, Box<dyn std::error::Error>> {
    match Cli::parse().command {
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
            f_sw,
            part,
            t_ambient,
            r_th_ca,
        } => {
            let s = jouleon_library::find(&part).ok_or(format!("unknown component: {part}"))?;
            let op = jouleon_core::topology::BuckOperatingPoint {
                v_in,
                v_out,
                i_out,
                i_ripple,
                f_sw,
            };
            let r_th = s.z_th_jc.r_th() + r_th_ca;
            let r = op.losses_coupled(&s.electrical, &s.electrical, (r_th, r_th), t_ambient)?;
            println!(
                "Buck {v_in} V → {v_out} V, {i_out} A, {:.0} kHz, D = {:.3}",
                f_sw / 1e3,
                op.duty()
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
        }
        Command::Check { dir, json } => return Ok(ExitCode::from(check(&dir, json))),
        Command::Transient {
            input,
            periodic,
            compact,
        } => return Ok(ExitCode::from(transient(&input, periodic, compact))),
        Command::Mcp {
            http,
            port,
            bind,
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
                mcp_http(server, bind, port)?
            } else {
                server.run_stdio()?
            }
        }
    }
    Ok(ExitCode::SUCCESS)
}
