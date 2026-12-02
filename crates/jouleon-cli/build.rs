//! Raises the main-thread stack of the `jouleon` binary on Windows MSVC to 16 MiB (default
//! 1 MiB): clap's derived parser for the many subcommands needs more than 1 MiB in debug
//! builds. `main` also runs the command on a thread with its own stack (`MAIN_STACK_BYTES`).

fn main() {
    let target = std::env::var("TARGET").unwrap_or_default();
    if target.ends_with("windows-msvc") {
        println!("cargo:rustc-link-arg-bins=/STACK:16777216");
    }
    println!("cargo:rerun-if-changed=build.rs");
}
