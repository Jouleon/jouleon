//! `jouleon` command line.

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
    /// Run the MCP server on stdin/stdout (for Claude Desktop, Claude Code, IDEs).
    Mcp,
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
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
        Command::Mcp => jouleon_mcp::serve_stdio()?,
    }
    Ok(())
}
